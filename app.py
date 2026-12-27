import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash
from seed import PRODUCTS, SPECS

app = Flask(__name__)
app.secret_key = "student-secret-key" 

DB_PATH = "shop.db"
CATEGORIES = ["Ноутбук", "Смартфон", "Видеокарта", "Наушники",
              "Монитор", "Планшет", "Игровая консоль", "SSD-накопитель",
              "Телевизор", "Умные часы", "Аксессуар", "Комплектующее"]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            category TEXT NOT NULL,
            description TEXT DEFAULT '',
            image TEXT DEFAULT 'images/default.svg'
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS specs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            value TEXT NOT NULL
        )
    """)

    count = conn.execute("SELECT COUNT(*) AS c FROM products").fetchone()["c"]
    if count == 0:
        conn.executemany(
            "INSERT INTO products (name, price, category, description, image) VALUES (?, ?, ?, ?, ?)",
            PRODUCTS
        )
        rows = []
        for p in conn.execute("SELECT id, name FROM products").fetchall():
            for n, v in SPECS.get(p["name"], []):
                rows.append((p["id"], n, v))
        conn.executemany("INSERT INTO specs (product_id, name, value) VALUES (?, ?, ?)", rows)

    conn.commit()
    conn.close()

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    cat = request.args.get("cat", "").strip()

    conn = get_db()
    sql = "SELECT * FROM products WHERE 1=1"
    params = []

    if q:
        sql += " AND name LIKE ?"
        params.append(f"%{q}%")

    if cat:
        sql += " AND category = ?"
        params.append(cat)

    sql += " ORDER BY id"
    products = conn.execute(sql, params).fetchall()
    conn.close()

    return render_template("index.html", products=products,
                           categories=CATEGORIES, q=q, cat=cat)


@app.route("/product/<int:pid>")
def product(pid):
    conn = get_db()
    p = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    specs = conn.execute(
        "SELECT name, value FROM specs WHERE product_id = ? ORDER BY id", (pid,)
    ).fetchall()
    conn.close()

    if not p:
        return "Товар не найден", 404
    return render_template("product.html", product=p, specs=specs)

@app.route("/product/<int:pid>/edit", methods=["GET", "POST"])
def edit_product(pid):
    conn = get_db()
    p = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()

    if not p:
        conn.close()
        return "Товар не найден", 404

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        price = request.form.get("price", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        image = request.form.get("image", p["image"]).strip() or p["image"]

        if not name or not price.isdigit() or not category:
            flash("Заполните имя, цену (число) и категорию")
            conn.close()
            return redirect(url_for("edit_product", pid=pid))

        conn.execute(
            "UPDATE products SET name=?, price=?, category=?, description=?, image=? WHERE id=?",
            (name, int(price), category, description, image, pid)
        )
        conn.commit()
        conn.close()
        flash("Товар обновлён")
        return redirect(url_for("product", pid=pid))

    conn.close()
    return render_template("edit.html", product=p, categories=CATEGORIES)

@app.route("/cart")
def cart():
    cart = session.get("cart", {})
    conn = get_db()
    items = []
    total = 0

    for pid, qty in cart.items():
        p = conn.execute("SELECT * FROM products WHERE id = ?", (int(pid),)).fetchone()
        if p:
            items.append({"product": p, "qty": qty, "sum": p["price"] * qty})
            total += p["price"] * qty

    conn.close()
    return render_template("cart.html", items=items, total=total)

@app.route("/cart/add/<int:pid>")
def cart_add(pid):
    cart = session.get("cart", {})
    cart[str(pid)] = cart.get(str(pid), 0) + 1
    session["cart"] = cart
    flash("Товар добавлен в корзину")
    return redirect(request.referrer or url_for("index"))

@app.route("/cart/remove/<int:pid>")
def cart_remove(pid):
    cart = session.get("cart", {})
    cart.pop(str(pid), None)
    session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/cart/clear")
def cart_clear():
    session.pop("cart", None)
    return redirect(url_for("cart"))

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        price = request.form.get("price", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        image = request.form.get("image", "images/default.svg").strip() or "images/default.svg"

        if not name or not price.isdigit() or not category:
            flash("Заполните имя, цену (число) и категорию")
            return redirect(url_for("admin"))

        conn = get_db()
        conn.execute(
            "INSERT INTO products (name, price, category, description, image) VALUES (?, ?, ?, ?, ?)",
            (name, int(price), category, description, image)
        )
        conn.commit()
        conn.close()
        flash("Товар добавлен")
        return redirect(url_for("index"))

    return render_template("admin.html", categories=CATEGORIES)

@app.context_processor
def inject_cart_count():
    cart = session.get("cart", {})
    return {"cart_count": sum(cart.values())}

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)