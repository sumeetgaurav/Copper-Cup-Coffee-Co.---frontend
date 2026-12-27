# Copper Cup Coffee Co.

A simple Python (Flask) frontend for a coffeehouse ordering experience — browse the menu,
customize drinks, manage a cart, check out, and track rewards. Styled with Tailwind CSS for
a polished, responsive UI. Built to be containerized with Docker and deployed to AWS
(no Kubernetes required).

> This is an original demo brand ("Copper Cup Coffee Co.") inspired by typical coffeehouse
> ordering apps. It does not use Starbucks' name, logo, or trademarks.

## Features

- **Home** — hero section, featured drinks
- **Menu** — category filters, search
- **Item detail** — size selection, quantity, add to cart
- **Cart** — update quantities, remove items, live subtotal/tax/total
- **Checkout** — mock payment form (no real payment processing)
- **Order confirmation** — order number + summary
- **Rewards** — star progress bar, tier, redeemable rewards
- **Profile** — mock account info + most recent order

## Tech Stack

- Python 3.12, Flask 3
- Jinja2 templates + Tailwind CSS (via CDN)
- Gunicorn (production WSGI server)
- Docker + GitHub Actions (or Jenkins) for CI/CD
- Deploys to a plain AWS EC2 instance (Docker, no Kubernetes/ECS required)

## Project Structure

```
.
├── app.py                 # Flask routes and app logic
├── data/menu.py            # Static menu catalog
├── templates/              # Jinja2 HTML templates
├── static/css/style.css    # Custom styles
├── static/js/main.js       # Mobile nav toggle
├── requirements.txt
├── Dockerfile
├── docker-compose.yml       # For local container testing
├── .github/workflows/deploy.yml  # Build -> Push to Docker Hub -> Deploy to EC2
├── Jenkinsfile              # Alternative: same pipeline for Jenkins
└── .dockerignore / .gitignore
```

## Run Locally (without Docker)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Visit http://localhost:8000

## Run with Docker

```bash
docker build -t coppercup-coffee:local .
docker run -p 8000:8000 -e SECRET_KEY=change-me coppercup-coffee:local
```

or with Docker Compose:

```bash
docker compose up --build
```

Visit http://localhost:8000

## CI/CD with GitHub Actions (recommended)

The included `.github/workflows/deploy.yml` builds the Docker image, pushes it to Docker Hub,
and deploys it to an EC2 instance over SSH — triggered on every push to `main`/`master`, or
manually via "Run workflow" in the Actions tab.

### Required GitHub repository secrets

Add these under **Settings → Secrets and variables → Actions → New repository secret**:

| Secret              | Value                                                                 |
|---------------------|------------------------------------------------------------------------|
| `DOCKERHUB_USERNAME`| Your Docker Hub username                                               |
| `DOCKERHUB_TOKEN`   | A Docker Hub access token (Account Settings → Security → New Access Token) |
| `EC2_HOST`          | Your EC2 instance's public IP or DNS name                              |
| `EC2_USERNAME`      | SSH user for the instance (`ec2-user` for Amazon Linux, `ubuntu` for Ubuntu) |
| `EC2_SSH_KEY`       | The **private** key (PEM contents) matching the instance's key pair    |
| `FLASK_SECRET_KEY`  | Any random string, used as the Flask session signing key in production |
| `SMTP_HOST`         | SMTP server host, e.g. `smtp.gmail.com`                                |
| `SMTP_PORT`         | SMTP server port, e.g. `587`                                            |
| `SMTP_USER`         | Sending account's email address                                        |
| `SMTP_PASSWORD`     | Sending account's app password (for Gmail: Google Account → Security → 2-Step Verification → App passwords) |
| `CONTACT_RECEIVER_EMAIL` | Inbox that should receive Contact Us submissions (e.g. `gauravsumeet@gmail.com`) |

The EC2 instance must already have Docker installed (see the setup steps below) and its
security group must allow inbound SSH (22) from GitHub Actions and HTTP (80) from the internet.

## CI/CD with Jenkins (alternative)

The included `Jenkinsfile` is an alternative pipeline if you prefer Jenkins over GitHub Actions.
It runs the same four stages:

1. **Checkout** — pulls the repo from source control
2. **Build Docker Image** — builds and tags the image
3. **Push to DockerHub** — pushes the image to Docker Hub
4. **Deploy to EC2** — SSHes into an EC2 instance, pulls the new image, and restarts the container

### Jenkins setup

1. Install the **Docker Pipeline** and **SSH Agent** plugins.
2. Add credentials in Jenkins:
   - `dockerhub-credentials` — Username/Password credential for Docker Hub.
   - `flask-secret-key` — Secret text credential; any random string (used as the Flask session key in production).
   - `ec2-ssh-key` — SSH Username with private key credential for your EC2 instance.
3. Edit the `EC2_HOST` value in the `Jenkinsfile` to match your instance (e.g. `ec2-user@<your-ec2-public-ip>`).
4. Create a new Pipeline job in Jenkins pointing at this repository; it will pick up the `Jenkinsfile` automatically.

## Deploying to AWS (EC2 + Docker, no Kubernetes)

### 1. Launch an EC2 instance

- AMI: Amazon Linux 2023 (or Ubuntu 22.04)
- Instance type: `t2.micro` / `t3.micro` is enough for this demo
- Security group: allow inbound **TCP 22** (SSH, restrict to your IP) and **TCP 80** (HTTP, from anywhere)

### 2. Install Docker on the instance

Amazon Linux:

```bash
sudo yum update -y
sudo yum install -y docker
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user
```

Ubuntu:

```bash
sudo apt update && sudo apt install -y docker.io
sudo systemctl enable --now docker
sudo usermod -aG docker ubuntu
```

Log out and back in (or `newgrp docker`) for the group change to apply.

### 3. Run the container

If you built/pushed an image via GitHub Actions, Jenkins, or manually pushed to Docker Hub:

```bash
docker pull <your-dockerhub-username>/coppercup-coffee:latest
docker run -d --name coppercup-coffee \
  --restart unless-stopped \
  -p 80:8000 \
  -e SECRET_KEY=<a-random-production-secret> \
  <your-dockerhub-username>/coppercup-coffee:latest
```

Visit `http://<your-ec2-public-ip>/` in a browser.

### 4. (Optional) One-time manual deploy without CI/CD

From your machine, with Docker installed locally:

```bash
docker build -t <your-dockerhub-username>/coppercup-coffee:latest .
docker push <your-dockerhub-username>/coppercup-coffee:latest
```

Then SSH into the EC2 instance and run the `docker pull` / `docker run` commands from step 3.

### Updating a running deployment

```bash
docker pull <your-dockerhub-username>/coppercup-coffee:latest
docker stop coppercup-coffee && docker rm coppercup-coffee
docker run -d --name coppercup-coffee --restart unless-stopped -p 80:8000 \
  -e SECRET_KEY=<same-production-secret> \
  <your-dockerhub-username>/coppercup-coffee:latest
```

This is exactly what the `deploy` job in `.github/workflows/deploy.yml` (or the `Deploy to EC2` stage in `Jenkinsfile`) automates.

## Environment Variables

| Variable     | Purpose                                      | Default (dev only)              |
|--------------|-----------------------------------------------|----------------------------------|
| `SECRET_KEY` | Flask session signing key — set a real secret in production | `dev-secret-key-change-in-production` |
| `PORT`       | Port the dev server listens on (local run only) | `8000`                           |
| `SMTP_HOST`  | SMTP server used to send Contact Us submissions | `smtp.gmail.com`                |
| `SMTP_PORT`  | SMTP server port | `587`                           |
| `SMTP_USER`  | Sending account's email address (must be set for Contact Us to work) | none |
| `SMTP_PASSWORD` | Sending account's app password | none |
| `CONTACT_RECEIVER_EMAIL` | Inbox that receives Contact Us submissions | `gauravsumeet@gmail.com` |

## Notes

- The cart and "last order" are stored in the server-side Flask session (signed cookie), so no database is required for this demo.
- Checkout is a mock form — no real payment is processed and no card data is transmitted or stored.
- No Kubernetes manifests are included by design; deployment targets a single Docker container on EC2.



  docker build -t coffee-shop:1.0 .  - Command to build Docker Images  # 1. Build the image
   docker images                                                        # 2. Confirm it exists
   docker run -d -p 8000:8000 --name coffee-shop coffee-shop:1.0 -      # 3. Create and start the container
   docker exec -it eb1a8e2def84 bash- To go inside the container
   docker ps