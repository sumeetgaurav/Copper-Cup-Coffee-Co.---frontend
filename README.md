# ☕ Copper Cup Coffee Co. — Frontend

> A Flask-based coffeehouse ordering web app, containerized with Docker and shipped to AWS EC2 through a fully automated **DevSecOps** pipeline (secret scanning → vulnerability scanning → static analysis → build → scan → deploy → live security test).

> **Trademark note:** "Copper Cup Coffee Co." is an original demo brand inspired by typical coffeehouse ordering apps. It does **not** use Starbucks' name, logo, or trademarks.

---

## 📑 Index

1. [System Architecture & DevSecOps Pipeline Diagrams](#1-system-architecture--devsecops-pipeline-diagrams)
2. [Prerequisites](#2-prerequisites)
3. [What This App Is About](#3-what-this-app-is-about)
4. [Technology Stack — Layer by Layer](#4-technology-stack--layer-by-layer)
5. [Folder Structure](#5-folder-structure)
6. [Dependencies](#6-dependencies)
7. [How It Gets Deployed & Executed on EC2 (Step by Step)](#7-how-it-gets-deployed--executed-on-ec2-step-by-step)
8. [Dockerfile & docker-compose.yml — Line by Line](#8-dockerfile--docker-composeyml--line-by-line)
9. [Running the Pulled Image Yourself on a Fresh EC2 Box](#9-running-the-pulled-image-yourself-on-a-fresh-ec2-box)
10. [DevSecOps Pipeline Stages — What Each One Does & Why](#10-devsecops-pipeline-stages--what-each-one-does--why)
11. [Troubleshooting — Container / App Not Running](#11-troubleshooting--container--app-not-running)

---

## 1. System Architecture & DevSecOps Pipeline Diagrams

### 1.1 System Design Architecture

```mermaid
flowchart TB
    U["🧑 User Browser"] -->|"HTTP :80"| SG["AWS Security Group\n(inbound 22, 80)"]
    SG --> EC2["AWS EC2 Instance\n(Ubuntu / Amazon Linux)"]

    subgraph EC2HOST["EC2 Host — Docker Engine"]
        direction TB
        COMPOSE["docker-compose.yml"] -->|"manages"| C["Container: coffee-shop\n(port 8000 → mapped to 80)"]
        C --> GUNICORN["Gunicorn WSGI\n(3 workers)"]
        GUNICORN --> FLASK["Flask App (app.py)"]
        FLASK --> TEMPLATES["Jinja2 Templates\n+ Tailwind CSS (CDN)"]
        FLASK --> MENU["In-memory Menu Catalog\n(data/menu.py)"]
        FLASK --> SESSION["Signed Cookie Session\n(cart / last order — no DB)"]
    end

    FLASK -->|"SMTP (Contact Us)"| SMTP["External SMTP Relay\n(e.g. smtp.gmail.com)"]
    SMTP --> INBOX["📧 Receiver Inbox"]

    REG["🐳 Docker Hub Registry\n<user>/coffee-shop:latest"] -->|"docker compose pull"| COMPOSE
    RUNNER["GitHub Actions\nSelf-hosted Runner"] -->|"SSH deploy"| EC2HOST
```

### 1.2 DevSecOps CI/CD Pipeline

```mermaid
flowchart LR
    T["git push → main"] --> S1["🔑 Secret Scanning\n(Gitleaks)"]
    S1 --> S2["🛡️ Trivy FS Scan\n(filesystem/deps)"]
    S2 --> S3["🧹 Code Linter\n(Ruff)"]
    S3 --> S4["🔍 SonarCloud Scan\n(static analysis)"]
    S4 --> S5["🐳 Docker Build\n+ Trivy Image Scan\n+ Push to Docker Hub"]
    S5 --> S6["🚀 Deploy to EC2\n(docker compose pull/up)"]
    S6 --> S7["🕷️ DAST Scan\n(OWASP ZAP baseline)"]

    style S1 fill:#7f1d1d,color:#fff
    style S2 fill:#7f1d1d,color:#fff
    style S3 fill:#1e3a8a,color:#fff
    style S4 fill:#1e3a8a,color:#fff
    style S5 fill:#14532d,color:#fff
    style S6 fill:#78350f,color:#fff
    style S7 fill:#581c87,color:#fff
```

Each stage only runs if the **previous one passes** (`needs:` dependency chain in `.github/workflows/devsecops-pipeline.yml`) — so a failed security gate stops the deployment before it ever reaches EC2.

---

## 2. Prerequisites

### Knowledge / accounts you need
- A **GitHub** account with Actions enabled on this repo, and permission to add repository **Secrets** and **Variables**.
- A **Docker Hub** account (to host the built image).
- A **SonarCloud** account + project (for the static-analysis stage).
- An **AWS** account with an **EC2 instance** already launched (Ubuntu 22.04+ or Amazon Linux 2023), with a **security group** allowing inbound `TCP 22` (SSH) and `TCP 80` (HTTP).
- A **self-hosted GitHub Actions runner** registered and running (the `Deploy-to-EC2` and `DAST-Scan` jobs use `runs-on: self-hosted`, not GitHub's hosted runners) — typically installed directly on the EC2 host or a machine with SSH/network access to it.
- An SMTP account (e.g. a Gmail account with an **App Password**) if you want the "Contact Us" feature to actually send email.

### Tools / CLI commands required

| Tool | Used for | Install check |
|---|---|---|
| **Git** | Cloning the repo | `git --version` |
| **Python 3.12** | Running the app locally without Docker | `python --version` |
| **pip** | Installing Python dependencies | `pip --version` |
| **Docker Engine** | Building/running the container | `docker --version` |
| **Docker Compose plugin** | `docker compose` commands | `docker compose version` |
| **SSH client** | Connecting to the EC2 instance | `ssh -V` |
| **curl** | Health-checking the running app | `curl --version` |

### Local project setup commands

```bash
git clone <this-repo-url>
cd Copper-Cup-Coffee-Co.---frontend
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
python app.py                 # visit http://localhost:8000
```

---

## 3. What This App Is About

**Copper Cup Coffee Co.** is a demo **coffeehouse ordering web app** — the kind of flow you'd see in a Starbucks-style mobile/web ordering experience, built purely as a DevSecOps showcase project (the app itself is intentionally simple; the real depth is in the pipeline around it).

What a user can do:
- Browse a **Home** page with featured drinks.
- Browse the full **Menu**, filter by category, and **search**.
- Open an **item detail** page, pick a size, set quantity, and add it to the cart.
- Manage the **Cart** — update quantities, remove items, see live subtotal/tax/total.
- **Checkout** with a mock payment form (no real payment processing, no card data stored).
- Land on an **Order Confirmation** page with an order number and summary.
- Track **Rewards** — a star progress bar and loyalty tier.
- View a **Profile** page with mock account info and the most recent order.
- Submit a **Contact Us** form, which emails the submission via SMTP.

There is **no database** — the cart and last order live only in the Flask **signed-cookie session**, and the menu catalog is a static Python list (`data/menu.py`). This keeps the app stateless and disposable, which matters a lot for how deployment works (see [§7](#7-how-it-gets-deployed--executed-on-ec2-step-by-step)): any instance of the container can be thrown away and replaced without needing to migrate data.

---

## 4. Technology Stack — Layer by Layer

| Layer | Technology | Role |
|---|---|---|
| **Presentation** | Jinja2 templates (`templates/*.html`) + Tailwind CSS (via CDN) + vanilla JS (`static/js/main.js`) | Renders the HTML pages and handles small client-side interactivity (e.g. mobile nav toggle) |
| **Application / Web Framework** | **Flask 3** (Python 3.12) — `app.py` | Defines all routes (`/`, `/menu`, `/cart`, `/checkout`, `/contact`, …), request handling, session management, business logic (cart totals, rewards tier) |
| **Data** | `data/menu.py` (static in-memory catalog) + Flask signed-cookie **session** | Acts as a lightweight substitute for a database — no persistence layer is needed for this demo |
| **Notifications** | Python `smtplib` + `email.message.EmailMessage` | Sends the "Contact Us" form submissions as email via an external SMTP relay |
| **WSGI / Production Server** | **Gunicorn** (3 workers) | Serves the Flask app in production instead of Flask's dev server — Flask's built-in server isn't meant for production traffic |
| **Containerization** | **Docker** (`python:3.12-slim` base image) | Packages the app + its runtime + dependencies into one portable, reproducible image |
| **Single-host Orchestration** | **Docker Compose** | Declares how the container should run (image, port mapping, env vars, restart policy) so it's reproducible instead of a long manual `docker run` command |
| **CI/CD** | **GitHub Actions** (reusable `workflow_call` workflows) | Automates scanning, building, and deploying on every push to `main` |
| **Security tooling** | Gitleaks, Trivy, Ruff, SonarCloud, OWASP ZAP | Shift-left + runtime security scanning at every stage of the pipeline (detailed in [§10](#10-devsecops-pipeline-stages--what-each-one-does--why)) |
| **Image Registry** | **Docker Hub** | Stores the built, scanned image that EC2 pulls from |
| **Infrastructure** | **AWS EC2** (Ubuntu/Amazon Linux) + a self-hosted GitHub Actions runner | The actual compute host that runs the container; no Kubernetes/ECS/Fargate — intentionally a single plain VM |

---

## 5. Folder Structure

```
Copper-Cup-Coffee-Co.---frontend/
│
├── .github/
│   └── workflows/
│       ├── devsecops-pipeline.yml   # Orchestrator: chains every stage below in order
│       ├── secret_scan.yml          # Stage 1 — Gitleaks secret scanning
│       ├── trivy_fs_scan.yml        # Stage 2 — Trivy filesystem/dependency scan
│       ├── lint_test.yml            # Stage 3 — Ruff lint
│       ├── sonar_scan.yml           # Stage 4 — SonarCloud static analysis
│       ├── docker.yml               # Stage 5 — Build image, Trivy image scan, push to Docker Hub
│       ├── cd.yml                   # Stage 6 — Deploy to EC2 via docker compose
│       └── dast_scan.yml            # Stage 7 — OWASP ZAP baseline scan on the live app
│
├── data/
│   └── menu.py                      # Static menu catalog (items, categories, sizes, search)
│
├── static/
│   ├── css/style.css                # Custom styles (on top of Tailwind)
│   └── js/main.js                   # Mobile nav toggle, small UI behavior
│
├── templates/                       # Jinja2 HTML templates
│   ├── base.html                    # Shared layout (nav, footer) extended by every page
│   ├── index.html                   # Home page
│   ├── menu.html                    # Menu listing + search/filter
│   ├── item.html                    # Item detail page
│   ├── cart.html                    # Cart page
│   ├── checkout.html                # Checkout (mock payment form)
│   ├── confirmation.html            # Order confirmation
│   ├── rewards.html                 # Rewards/loyalty page
│   ├── profile.html                 # Mock profile + order history
│   ├── contact.html                 # Contact Us form
│   └── 404.html                     # Custom 404 page
│
├── app.py                           # Flask app: all routes + business logic
├── requirements.txt                 # Python runtime dependencies
├── Dockerfile                       # Builds the production container image
├── docker-compose.yml               # Declares how the container runs on EC2
├── sonar-project.properties         # SonarCloud project configuration
├── Jenkinsfile                      # Legacy/alternative pipeline (Jenkins) — superseded by GitHub Actions
├── .dockerignore                    # Files excluded from the Docker build context
└── .gitignore                       # Files excluded from Git
```

---

## 6. Dependencies

From `requirements.txt` — the app is deliberately minimal, with **no database driver, no ORM, and no frontend build toolchain**:

| Package | Version | Why it's needed |
|---|---|---|
| `Flask` | `3.0.3` | The web framework — routing, templating (Jinja2 ships with Flask), sessions, request handling |
| `gunicorn` | `22.0.0` | Production-grade WSGI HTTP server that actually runs the Flask app inside the container |

Additional tools used **only in CI**, not shipped in the runtime image:
- `ruff` — Python linter (installed on the fly in `lint_test.yml`)
- Tailwind CSS — pulled in client-side via CDN `<script>`/`<link>` in `base.html`, not an npm dependency

---

## 7. How It Gets Deployed & Executed on EC2 (Step by Step)

Deployment is handled entirely by `.github/workflows/cd.yml`, triggered as the `Deploy-to-EC2` job inside `devsecops-pipeline.yml`, **after** the image has already been built and scanned. Here is exactly what happens, in order:

**Prerequisite — Docker & Docker Compose already installed on the EC2 host**
None of the steps below install Docker. The pipeline assumes the EC2 instance already has the Docker engine and the `docker compose` plugin set up — this is a one-time, manual setup step done before the workflow ever runs (see [§9.1](#91-install-docker) for the exact `apt`/`yum` commands). If the host is missing either one, `docker compose pull`/`up -d` in Step 3 below will simply fail.

**Step 1 — Checkout the repo on the runner**
`actions/checkout@v4` pulls the repository onto the self-hosted runner, so the latest `docker-compose.yml` is available to copy.

**Step 2 — Copy `docker-compose.yml` to the EC2 host**
`appleboy/scp-action` securely copies the repo's `docker-compose.yml` file over SSH into `~/coffee-shop/` on the EC2 instance. This ensures EC2 always has the exact compose file version matching the current commit — not a stale one someone edited manually.

**Step 3 — SSH into EC2 and run the deploy script**
`appleboy/ssh-action` opens an SSH session (using `EC2_HOST`, `EC2_USERNAME`, `EC2_SSH_KEY` secrets) and runs a script on the instance:

1. `export IMAGE=...` / `export CONTAINER_NAME=...` / `export SECRET_KEY=...` / SMTP vars — these populate the shell environment so `docker compose` can substitute the `${VARIABLE}` placeholders inside `docker-compose.yml`.
2. `docker login` — authenticates to Docker Hub using the `DOCKERHUB_USERNAME` variable and `DOCKERHUB_TOKEN` secret, piped in via stdin (never exposed in process args/logs).
3. `docker compose -f ~/coffee-shop/docker-compose.yml pull` — downloads the newly-built `coffee-shop:latest` image. The **old container keeps running** during this — there's no downtime yet.
4. `docker compose -f ~/coffee-shop/docker-compose.yml up -d --remove-orphans` — this is the actual swap: Compose detects the service's image changed, **stops and removes the old `coffee-shop` container**, then creates and starts a new one from the freshly pulled image, in detached mode (`-d`). `--remove-orphans` also removes any containers for services that no longer exist in the compose file.
5. `docker image prune -af --filter "until=48h"` — deletes unused/dangling Docker **images** older than 48 hours, so old image layers don't fill up the EC2 disk over repeated deploys. (This prunes images, not containers — the container cleanup already happened in step 4.)

**Step 4 — DAST scan confirms it's actually live**
Immediately after, the `DAST-Scan` job SSHes in again, polls `http://localhost/` until it responds (up to 60s), and only then runs the OWASP ZAP baseline scan — so a broken deploy is caught right away as a failed health check, independent of the security findings.

---

## 8. Dockerfile & docker-compose.yml — Line by Line

### `Dockerfile`

```dockerfile
FROM python:3.12-slim
```
Starts from the official slim Python 3.12 base image — small attack surface and image size compared to the full `python:3.12` image, while still having Python + pip preinstalled.

```dockerfile
WORKDIR /app
```
Sets `/app` as the working directory inside the container — every subsequent `COPY`/`RUN`/`CMD` is relative to this path.

```dockerfile
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
```
- `PYTHONDONTWRITEBYTECODE=1` stops Python from writing `.pyc` files into the image/container filesystem — unnecessary clutter in a throwaway container.
- `PYTHONUNBUFFERED=1` forces stdout/stderr to be unbuffered, so `print`/log output shows up immediately in `docker logs` instead of being buffered and delayed.

```dockerfile
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
```
Copies **only** `requirements.txt` first and installs dependencies before copying the rest of the source code. This is a Docker layer-caching optimization: as long as `requirements.txt` doesn't change, Docker reuses this cached layer on rebuilds instead of reinstalling Flask/Gunicorn every time the app code changes. `--no-cache-dir` keeps pip's download cache out of the image, shrinking its size.

```dockerfile
COPY . .
```
Copies the rest of the application source code (`app.py`, `data/`, `templates/`, `static/`, etc.) into `/app`. Files listed in `.dockerignore` (`.git`, `.venv`, `README.md`, `__pycache__`, etc.) are excluded from this copy.

```dockerfile
EXPOSE 8000
```
Documents that the container listens on port 8000. This is purely informational/metadata — it does **not** actually publish the port; that's done separately via `-p`/`ports:` at run time.

```dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "3", "app:app"]
```
The container's default startup command: runs **Gunicorn**, binding to all interfaces on port 8000, with 3 worker processes, serving the `app` Flask object from the `app` module (`app.py`). This replaces Flask's own dev server (which `app.py`'s `if __name__ == "__main__"` block uses for *local* runs only) with a production-ready WSGI server.

### `docker-compose.yml`

```yaml
services:
  app:
```
Declares one service named `app`. This name is just an internal label Compose uses (for `docker compose logs app`, networking, etc.) — it is **not** the container's actual name.

```yaml
    image: ${IMAGE}
```
The image to run, read from the `IMAGE` environment variable at the time `docker compose` is invoked (set by `cd.yml` to `<dockerhub-username>/coffee-shop:latest`). This keeps the compose file generic — it doesn't hardcode a registry username.

```yaml
    container_name: ${CONTAINER_NAME}
```
Pins the actual Docker container name (resolved to `coffee-shop`) regardless of the service's internal name (`app`). This gives a stable, predictable name for `docker ps`/`docker logs`/`docker exec` on the EC2 host.

```yaml
    ports:
      - "80:8000"
```
Maps host port **80** (what the public internet hits) to container port **8000** (what Gunicorn listens on inside the container). This is why no `sudo`/root is needed inside the container, yet the app is still reachable on the standard HTTP port externally.

```yaml
    environment:
      - SECRET_KEY=${SECRET_KEY}
      - SMTP_HOST=${SMTP_HOST}
      - SMTP_PORT=${SMTP_PORT}
      - SMTP_USER=${SMTP_USER}
      - SMTP_PASSWORD=${SMTP_PASSWORD}
      - CONTACT_RECEIVER_EMAIL=${CONTACT_RECEIVER_EMAIL}
```
Passes secrets/config into the container as environment variables, each itself substituted from the host shell's environment (which `cd.yml` populates from GitHub Secrets just before running `docker compose`). `app.py` reads these via `os.environ.get(...)` — e.g. `SECRET_KEY` signs the Flask session cookie, and the `SMTP_*` vars configure the Contact Us emailer. None of these are baked into the image itself, so the same image can be reused across environments with different secrets.

```yaml
    restart: unless-stopped
```
Tells Docker to automatically restart this container if it crashes or the EC2 instance/Docker daemon reboots — **unless** someone explicitly ran `docker stop` on it. This is what gives the app resilience without needing a process supervisor.

---

## 9. Running the Pulled Image Yourself on a Fresh EC2 Box

If someone just wants to pull the published image and run it on a brand-new **Ubuntu** or **Amazon Linux** EC2 instance (no GitHub Actions involved), here's every command, explained.

### 9.1 Install Docker

**Ubuntu:**
```bash
# Remove any older/conflicting Docker packages first (e.g. docker.io) —
# leaving one running while installing another is what causes the
# "no sockets found via socket activation" failure below.
sudo apt-get remove -y docker docker-engine docker.io containerd runc 2>/dev/null || true

sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo \
  "deb [arch=\"$(dpkg --print-architecture)\" signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  \"$(. /etc/os-release && echo "$VERSION_CODENAME")\" stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
docker compose version
```
- Installs Docker **from Docker's own official repo** (not Ubuntu's `docker.io` package), which ships the engine, CLI, Buildx, and the `docker compose` plugin together — no separate compose install step needed.
- `systemctl enable --now docker` starts the Docker daemon now **and** on every future boot.
- `usermod -aG docker $USER` lets you run `docker` without `sudo`. This only affects your **own shell** (log out/in, or run `newgrp docker`) — if a GitHub Actions self-hosted runner is also on this box, its service must be **restarted** separately to pick up the new group (see §11's socket-activation entry for why, and the runner-restart command there).

**Amazon Linux:**
```bash
sudo yum update -y
sudo yum install -y docker
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user
```
Same idea, using `yum` and the `ec2-user` default login.

```bash
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
docker compose version
```
Amazon Linux's `yum` repos don't ship a `docker-compose-plugin` package, so the Compose CLI plugin is installed by downloading the official binary straight from the [Docker Compose releases page](https://github.com/docker/compose/releases) into Docker's CLI plugins directory, then marking it executable.

### 9.2 Pull the image

```bash
docker pull <dockerhub-username>/coffee-shop:latest
```
Downloads the image layers from Docker Hub. If the repository is private, run `docker login` first with your Docker Hub credentials.

### 9.3 Run it

**Option A — plain `docker run` (fastest, no compose file needed):**
```bash
docker run -d \
  --name coffee-shop \
  --restart unless-stopped \
  -p 80:8000 \
  -e SECRET_KEY="some-random-production-secret" \
  -e SMTP_USER="you@gmail.com" \
  -e SMTP_PASSWORD="your-app-password" \
  -e CONTACT_RECEIVER_EMAIL="you@gmail.com" \
  <dockerhub-username>/coffee-shop:latest
```
- `-d` — detached (runs in the background).
- `--name coffee-shop` — fixed container name.
- `--restart unless-stopped` — same resilience behavior as the compose file.
- `-p 80:8000` — exposes it on the standard HTTP port.
- `-e` — sets each environment variable the app reads at startup.

**Option B — using the repo's `docker-compose.yml`:**
```bash
export IMAGE="<dockerhub-username>/coffee-shop:latest"
export CONTAINER_NAME="coffee-shop"
export SECRET_KEY="some-random-production-secret"
export SMTP_HOST="smtp.gmail.com"
export SMTP_PORT="587"
export SMTP_USER="you@gmail.com"
export SMTP_PASSWORD="your-app-password"
export CONTACT_RECEIVER_EMAIL="you@gmail.com"

docker compose -f docker-compose.yml up -d
```
This mirrors exactly what `cd.yml` does on every automated deploy.

### 9.4 Confirm it's running

```bash
docker ps                      # shows the running container, its ports, uptime
curl http://localhost          # should return the home page HTML
```
Then visit `http://<your-ec2-public-ip>/` in a browser (make sure the EC2 security group allows inbound TCP 80).

### 9.5 Go inside the running container

```bash
docker exec -it coffee-shop bash
```
- `exec` — runs a new command inside an *already running* container (as opposed to `docker run`, which starts a brand-new one).
- `-it` — interactive + allocates a TTY, so you get a usable shell prompt.
- `bash` — the shell to launch (available here because the base image is Debian-based `python:3.12-slim`).

Once inside, you can inspect the app directly, e.g.:
```bash
ls /app                # see the copied source files
env | grep SMTP         # confirm env vars were passed in correctly
ps aux                  # see the gunicorn worker processes
exit                     # leave the container shell (container keeps running)
```

---

## 10. DevSecOps Pipeline Stages — What Each One Does & Why

The pipeline is defined in `.github/workflows/devsecops-pipeline.yml`, which chains seven reusable workflows with `needs:` so each stage **gates** the next — if one fails, the pipeline stops and nothing further (including deployment) happens.

| # | Stage | Tool | Significance |
|---|---|---|---|
| 1 | **Secret Scanning** | [Gitleaks](https://github.com/gitleaks/gitleaks) | Scans the full git history/diff for committed secrets (API keys, passwords, tokens). Runs **first**, before anything else even builds — leaking a credential is the single worst outcome a pipeline can let through, so it's caught at the earliest possible point. |
| 2 | **Trivy FS Scan** | [Trivy](https://aquasecurity.github.io/trivy/) (filesystem mode) | Scans the repository's source and dependency manifests (`requirements.txt`) for known CVEs (`CRITICAL`/`HIGH`) *before* a Docker image is even built. This is "shift-left" security — catching a vulnerable dependency before wasting time building/pushing an image that would fail later anyway. |
| 3 | **Code Linter** | [Ruff](https://docs.astral.sh/ruff/) | Enforces PEP 8 / Python code-quality rules. Not a security tool per se, but catches bugs, unused imports, and style issues that make code harder to review and secure. |
| 4 | **SonarCloud Scan** | [SonarCloud](https://sonarcloud.io/) | Deeper static analysis — bugs, code smells, maintainability issues, and security "hotspots" (e.g. unsafe string handling) that simple linting won't catch. |
| 5 | **Docker Build + Image Scan + Push** | Docker Buildx + Trivy (image mode) + `docker push` | Builds the actual production image, then runs Trivy **against the built image** (catching vulnerable OS packages in the base image layer, not just app dependencies) — the image is only pushed to Docker Hub if this scan passes. This stops a vulnerable image from ever reaching the registry, let alone production. |
| 6 | **Deploy to EC2** | `docker compose` over SSH (self-hosted runner) | Pulls the newly scanned-and-approved image onto the EC2 host and recreates the running container (see [§7](#7-how-it-gets-deployed--executed-on-ec2-step-by-step) for the full breakdown). Only reachable after every prior gate has passed. |
| 7 | **DAST Scan** | [OWASP ZAP](https://www.zaproxy.org/) baseline scan | A **black-box** scan against the *actually running* app on EC2 — checking for runtime issues static analysis can't see (missing security headers, reflected content, etc.). It first waits for a health check, so a broken deployment fails loudly as an infra problem rather than being misreported as a security finding. ZAP findings are report-only (uploaded as a build artifact) and don't fail the pipeline — only a non-responsive app does, since by this point the risk has already shifted from "should we ship this" to "is it actually live." |

---

## 11. Troubleshooting — Container / App Not Running

Run these directly on the EC2 host (SSH in first: `ssh <user>@<ec2-host>`).

**Is the container even running?**
```bash
docker ps -a
```
Shows all containers (running or stopped) with their status/exit code. If `coffee-shop` shows `Exited (1)` or similar, it crashed on startup.

**Check the application logs:**
```bash
docker logs coffee-shop --tail 100 -f
```
Tails the last 100 lines and follows new output — look for a Python traceback or a Gunicorn worker boot failure.

**Check Compose's view of things:**
```bash
docker compose -f ~/coffee-shop/docker-compose.yml ps
docker compose -f ~/coffee-shop/docker-compose.yml logs -f
```

**Inspect container details (env vars, restart count, port mappings):**
```bash
docker inspect coffee-shop
```

**Get a shell inside the (running) container to poke around:**
```bash
docker exec -it coffee-shop bash
```

**Confirm the app responds locally on the host:**
```bash
curl -v http://localhost/
```
If this fails but the container is "running," the problem is usually the app not actually binding inside the container — check logs.

**Is port 80 actually free / bound to Docker?**
```bash
sudo ss -tulpn | grep ':80'
```
If another process already holds port 80, Docker will fail to start the container with a "port is already allocated" error.

**Check the Docker daemon itself:**
```bash
sudo systemctl status docker
sudo journalctl -u docker --since "10 min ago"
```

**`docker.service` fails with `no sockets found via socket activation` / `docker.socket` shows `service-start-limit-hit`:**
This happens when `docker.socket`'s unit file changed while an older Docker package (e.g. `docker.io`) was still running — systemd is left holding a stale socket file descriptor and refuses to restart until cleared. Typically follows right after installing/upgrading Docker (see §9.1). Fix:
```bash
sudo systemctl daemon-reload
sudo systemctl reset-failed docker.socket docker.service
sudo systemctl restart docker.socket
sudo systemctl start docker.service
docker run --rm hello-world   # confirms the daemon is healthy again
```
If a GitHub Actions self-hosted runner lives on this box, restart it too so it picks up the `docker` group membership from `usermod -aG docker $USER` (adding a user to a group never affects an already-running service):
```bash
RUNNER_SVC=$(systemctl list-units --type=service --all --no-legend | awk '{print $1}' | grep '^actions\.runner\.' | head -n1)
sudo systemctl restart "$RUNNER_SVC"
```

**Resource problems (image pull failed, container won't start):**
```bash
df -h          # disk full?
free -h        # out of memory?
docker stats   # live CPU/mem usage per container
```

**Clean up and retry a fresh deploy manually:**
```bash
docker compose -f ~/coffee-shop/docker-compose.yml down
docker compose -f ~/coffee-shop/docker-compose.yml pull
docker compose -f ~/coffee-shop/docker-compose.yml up -d
```

**Check the EC2 Security Group** (not a Docker command, but the #1 cause of "it's running but I can't reach it in the browser"): confirm inbound rules allow `TCP 80` from `0.0.0.0/0` and `TCP 22` from your IP.
