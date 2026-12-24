"""Static menu catalog for Copper Cup Coffee Co."""

CATEGORIES = ["Hot Coffee", "Cold Coffee", "Tea & More", "Frappe", "Bakery"]

MENU = [
    {
        "id": "hc-latte",
        "name": "Caramel Latte",
        "category": "Hot Coffee",
        "icon": "☕",
        "description": "Rich espresso with steamed milk and a ribbon of buttery caramel.",
        "calories": 240,
        "base_price": 4.25,
    },
    {
        "id": "hc-americano",
        "name": "Classic Americano",
        "category": "Hot Coffee",
        "icon": "☕",
        "description": "Bold espresso shots topped with hot water for a smooth, light crema.",
        "calories": 15,
        "base_price": 3.25,
    },
    {
        "id": "hc-mocha",
        "name": "Double Mocha",
        "category": "Hot Coffee",
        "icon": "☕",
        "description": "Espresso, steamed milk, and rich chocolate sauce, finished with whipped cream.",
        "calories": 360,
        "base_price": 4.75,
    },
    {
        "id": "hc-cappuccino",
        "name": "Velvet Cappuccino",
        "category": "Hot Coffee",
        "icon": "☕",
        "description": "Equal parts espresso, steamed milk, and silky micro-foam.",
        "calories": 140,
        "base_price": 3.95,
    },
    {
        "id": "cc-coldbrew",
        "name": "Slow Cold Brew",
        "category": "Cold Coffee",
        "icon": "🧊",
        "description": "Steeped for 20 hours for a smooth, naturally sweet, low-acid finish.",
        "calories": 20,
        "base_price": 3.95,
    },
    {
        "id": "cc-icedlatte",
        "name": "Iced Vanilla Latte",
        "category": "Cold Coffee",
        "icon": "🧊",
        "description": "Espresso and cold milk over ice, sweetened with real vanilla.",
        "calories": 190,
        "base_price": 4.45,
    },
    {
        "id": "cc-nitro",
        "name": "Nitro Cold Brew",
        "category": "Cold Coffee",
        "icon": "🧊",
        "description": "Cold brew infused with nitrogen for a cascading, creamy pour.",
        "calories": 10,
        "base_price": 4.65,
    },
    {
        "id": "tm-chailatte",
        "name": "Spiced Chai Latte",
        "category": "Tea & More",
        "icon": "🍵",
        "description": "Black tea infused with cinnamon, clove, and cardamom, steamed with milk.",
        "calories": 200,
        "base_price": 4.15,
    },
    {
        "id": "tm-matcha",
        "name": "Matcha Green Tea Latte",
        "category": "Tea & More",
        "icon": "🍵",
        "description": "Smooth matcha whisked with steamed milk for an earthy, vibrant sip.",
        "calories": 220,
        "base_price": 4.55,
    },
    {
        "id": "fr-caramel",
        "name": "Caramel Frappe",
        "category": "Frappe",
        "icon": "🥤",
        "description": "Blended coffee, milk, and caramel, topped with whipped cream.",
        "calories": 410,
        "base_price": 5.25,
    },
    {
        "id": "fr-mocha",
        "name": "Double Chocolate Frappe",
        "category": "Frappe",
        "icon": "🥤",
        "description": "A chocolate lover's blend topped with chocolate drizzle.",
        "calories": 430,
        "base_price": 5.25,
    },
    {
        "id": "bk-croissant",
        "name": "Butter Croissant",
        "category": "Bakery",
        "icon": "🥐",
        "description": "Flaky, buttery, and baked fresh every morning.",
        "calories": 280,
        "base_price": 3.25,
    },
    {
        "id": "bk-muffin",
        "name": "Blueberry Muffin",
        "category": "Bakery",
        "icon": "🧁",
        "description": "Loaded with real blueberries and a hint of lemon zest.",
        "calories": 350,
        "base_price": 3.45,
    },
]

SIZES = [
    {"label": "Small", "delta": -0.40},
    {"label": "Medium", "delta": 0.0},
    {"label": "Large", "delta": 0.60},
]


def get_item(item_id):
    return next((item for item in MENU if item["id"] == item_id), None)


def search_menu(query):
    q = (query or "").strip().lower()
    if not q:
        return MENU
    return [
        item
        for item in MENU
        if q in item["name"].lower() or q in item["description"].lower()
    ]
