import os
import uuid
from datetime import datetime

from flask import Flask, flash, redirect, render_template, request, session, url_for

from data.menu import CATEGORIES, MENU, SIZES, get_item, search_menu

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

REWARD_TIERS = [
    {"name": "Green", "min_stars": 0},
    {"name": "Gold", "min_stars": 300},
]


def get_cart():
    return session.setdefault("cart", {})


def cart_summary(cart):
    lines = list(cart.values())
    subtotal = sum(i["price"] * i["qty"] for i in lines)
    tax = round(subtotal * 0.0825, 2)
    total = round(subtotal + tax, 2)
    count = sum(i["qty"] for i in lines)
    return {
        "lines": lines,
        "subtotal": round(subtotal, 2),
        "tax": tax,
        "total": total,
        "count": count,
    }


@app.context_processor
def inject_cart_count():
    cart = session.get("cart", {})
    return {"cart_count": sum(i["qty"] for i in cart.values())}


@app.route("/")
def home():
    featured = MENU[:4]
    return render_template("index.html", featured=featured)


@app.route("/menu")
def menu():
    active_category = request.args.get("category", "All")
    if active_category == "All":
        items = MENU
    else:
        items = [i for i in MENU if i["category"] == active_category]
    return render_template(
        "menu.html",
        items=items,
        categories=["All"] + CATEGORIES,
        active_category=active_category,
    )


@app.route("/search")
def search():
    query = request.args.get("q", "")
    results = search_menu(query)
    return render_template("menu.html", items=results, categories=["All"] + CATEGORIES,
                            active_category="All", search_query=query)


@app.route("/menu/<item_id>")
def item_detail(item_id):
    item = get_item(item_id)
    if not item:
        flash("That item could not be found.", "error")
        return redirect(url_for("menu"))
    return render_template("item.html", item=item, sizes=SIZES)


@app.route("/cart/add/<item_id>", methods=["POST"])
def add_to_cart(item_id):
    item = get_item(item_id)
    if not item:
        flash("That item could not be found.", "error")
        return redirect(url_for("menu"))

    size_label = request.form.get("size", "Medium")
    qty = max(1, int(request.form.get("qty", 1)))
    size = next((s for s in SIZES if s["label"] == size_label), SIZES[1])
    price = round(item["base_price"] + size["delta"], 2)
    line_key = f"{item_id}:{size_label}"

    cart = get_cart()
    if line_key in cart:
        cart[line_key]["qty"] += qty
    else:
        cart[line_key] = {
            "key": line_key,
            "item_id": item_id,
            "name": item["name"],
            "icon": item["icon"],
            "size": size_label,
            "price": price,
            "qty": qty,
        }
    session.modified = True
    flash(f"Added {qty} x {item['name']} ({size_label}) to your cart.", "success")
    return redirect(url_for("menu"))


@app.route("/cart/update/<line_key>", methods=["POST"])
def update_cart(line_key):
    cart = get_cart()
    if line_key in cart:
        qty = int(request.form.get("qty", 1))
        if qty <= 0:
            cart.pop(line_key, None)
        else:
            cart[line_key]["qty"] = qty
        session.modified = True
    return redirect(url_for("cart"))


@app.route("/cart/remove/<line_key>", methods=["POST"])
def remove_from_cart(line_key):
    cart = get_cart()
    cart.pop(line_key, None)
    session.modified = True
    return redirect(url_for("cart"))


@app.route("/cart")
def cart():
    summary = cart_summary(get_cart())
    return render_template("cart.html", summary=summary)


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    summary = cart_summary(get_cart())
    if not summary["lines"]:
        flash("Your cart is empty. Add something tasty first!", "error")
        return redirect(url_for("menu"))

    if request.method == "POST":
        order_id = uuid.uuid4().hex[:8].upper()
        session["last_order"] = {
            "id": order_id,
            "lines": summary["lines"],
            "total": summary["total"],
            "placed_at": datetime.now().strftime("%b %d, %Y %I:%M %p"),
            "name": request.form.get("name", "Guest"),
        }
        session["cart"] = {}
        session.modified = True
        return redirect(url_for("order_confirmation", order_id=order_id))

    return render_template("checkout.html", summary=summary)


@app.route("/order-confirmation/<order_id>")
def order_confirmation(order_id):
    order = session.get("last_order")
    if not order or order["id"] != order_id:
        return redirect(url_for("home"))
    return render_template("confirmation.html", order=order)


@app.route("/rewards")
def rewards():
    stars = 165
    tier = REWARD_TIERS[0]
    for t in REWARD_TIERS:
        if stars >= t["min_stars"]:
            tier = t
    next_tier = next((t for t in REWARD_TIERS if t["min_stars"] > stars), None)
    progress = 100
    if next_tier:
        progress = int((stars / next_tier["min_stars"]) * 100)
    return render_template(
        "rewards.html", stars=stars, tier=tier, next_tier=next_tier, progress=progress
    )


@app.route("/profile")
def profile():
    history = session.get("last_order")
    return render_template("profile.html", history=history)


@app.errorhandler(404)
def not_found(_e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=True)
