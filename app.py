import os
import sqlite3
from datetime import date, datetime, timedelta
from functools import wraps

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.environ.get("KAINWISE_DATABASE", os.path.join(BASE_DIR, "kainwise.db"))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("KAINWISE_SECRET_KEY", "kainwise-development-only-change-me")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with app.open_resource("schema.sql", mode="r") as schema_file:
        db.executescript(schema_file.read())
    db.commit()


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return get_db().execute(
        "SELECT u.*, h.id AS household_id, h.name AS household_name "
        "FROM users u LEFT JOIN households h ON h.owner_id = u.id "
        "WHERE u.id = ?", (user_id,)
    ).fetchone()


@app.cli.command("init-db")
def init_db_command():
    init_db()
    print("Initialized SQLite database.")


@app.before_request
def ensure_database():
    if not os.path.exists(DATABASE):
        init_db()


@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 6:
            flash("Enter your name, email, and a password with at least 6 characters.")
            return render_template("register.html")

        db = get_db()
        if db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
            flash("An account with that email already exists.")
            return render_template("register.html")

        cursor = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        user_id = cursor.lastrowid
        household = db.execute(
            "INSERT INTO households (name, owner_id) VALUES (?, ?)",
            (f"{name}'s Household", user_id),
        )
        db.execute(
            "INSERT INTO household_members (household_id, user_id, role) VALUES (?, ?, 'owner')",
            (household.lastrowid, user_id),
        )
        db.commit()
        session.clear()
        session["user_id"] = user_id
        flash("Welcome to KAINWISE!")
        return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.")
            return render_template("login.html")
        session.clear()
        session["user_id"] = user["id"]
        return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    user = current_user()
    household_id = user["household_id"]
    today = date.today()

    items = db.execute(
        "SELECT * FROM food_items WHERE household_id = ? AND status = 'available' "
        "ORDER BY CASE WHEN expiration_date IS NULL THEN 1 ELSE 0 END, "
        "expiration_date ASC, name ASC",
        (household_id,),
    ).fetchall()

    use_first = []
    for item in items:
        days_left = None
        if item["expiration_date"]:
            days_left = (date.fromisoformat(item["expiration_date"]) - today).days
        if item["priority"] or (days_left is not None and days_left <= 7):
            use_first.append(dict(item, days_left=days_left))

    shopping_count = db.execute(
        "SELECT COUNT(*) AS count FROM shopping_items "
        "WHERE household_id = ? AND purchased = 0",
        (household_id,),
    ).fetchone()["count"]
    waste_total = db.execute(
        "SELECT COALESCE(SUM(estimated_cost), 0) AS total "
        "FROM waste_records WHERE household_id = ?", (household_id,)
    ).fetchone()["total"]

    return render_template(
        "dashboard.html",
        user=user,
        items=items,
        use_first=use_first,
        shopping_count=shopping_count,
        waste_total=waste_total,
        today=today,
    )


@app.route("/inventory", methods=["GET", "POST"])
@login_required
def inventory():
    db = get_db()
    user = current_user()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        quantity = request.form.get("quantity", "").strip()
        location = request.form.get("location", "").strip()
        expiration_date = request.form.get("expiration_date", "").strip() or None
        purchase_date = request.form.get("purchase_date", "").strip() or None
        priority = 1 if request.form.get("priority") else 0
        if not name:
            flash("Food name is required.")
            return redirect(url_for("inventory"))
        db.execute(
            "INSERT INTO food_items "
            "(household_id, name, quantity, location, purchase_date, expiration_date, priority) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["household_id"], name, quantity, location, purchase_date, expiration_date, priority),
        )
        db.commit()
        flash(f"{name} was added to the inventory.")
        return redirect(url_for("inventory"))

    items = db.execute(
        "SELECT * FROM food_items WHERE household_id = ? AND status = 'available' "
        "ORDER BY CASE WHEN expiration_date IS NULL THEN 1 ELSE 0 END, "
        "expiration_date ASC, name ASC",
        (user["household_id"],),
    ).fetchall()
    return render_template("inventory.html", user=user, items=items)


@app.route("/items/<int:item_id>/<action>", methods=["POST"])
@login_required
def item_action(item_id, action):
    db = get_db()
    user = current_user()
    item = db.execute(
        "SELECT * FROM food_items WHERE id = ? AND household_id = ?",
        (item_id, user["household_id"]),
    ).fetchone()
    if item is None:
        flash("Item not found.")
        return redirect(url_for("inventory"))

    if action == "consume":
        db.execute("UPDATE food_items SET status = 'consumed' WHERE id = ?", (item_id,))
        flash(f"{item['name']} marked as consumed.")
    elif action == "priority":
        db.execute("UPDATE food_items SET priority = ? WHERE id = ?", (0 if item["priority"] else 1, item_id))
    elif action == "delete":
        db.execute("DELETE FROM food_items WHERE id = ?", (item_id,))
        flash(f"{item['name']} removed.")
    db.commit()
    return redirect(request.referrer or url_for("inventory"))


@app.route("/leftovers", methods=["GET", "POST"])
@login_required
def leftovers():
    db = get_db()
    user = current_user()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        stored_date = request.form.get("stored_date", "").strip() or date.today().isoformat()
        if name:
            db.execute(
                "INSERT INTO leftovers (household_id, name, quantity, stored_date) VALUES (?, ?, ?, ?)",
                (user["household_id"], name, request.form.get("quantity", "").strip(), stored_date),
            )
            db.commit()
            flash(f"{name} added to leftovers.")
        return redirect(url_for("leftovers"))
    records = db.execute(
        "SELECT * FROM leftovers WHERE household_id = ? ORDER BY "
        "CASE WHEN status = 'available' THEN 0 ELSE 1 END, stored_date DESC",
        (user["household_id"],),
    ).fetchall()
    return render_template("leftovers.html", user=user, records=records)


@app.route("/leftovers/<int:leftover_id>/<action>", methods=["POST"])
@login_required
def leftover_action(leftover_id, action):
    db = get_db()
    user = current_user()
    if action == "consume":
        db.execute(
            "UPDATE leftovers SET status = 'consumed' WHERE id = ? AND household_id = ?",
            (leftover_id, user["household_id"]),
        )
    elif action == "delete":
        db.execute(
            "DELETE FROM leftovers WHERE id = ? AND household_id = ?",
            (leftover_id, user["household_id"]),
        )
    db.commit()
    return redirect(url_for("leftovers"))


@app.route("/shopping", methods=["GET", "POST"])
@login_required
def shopping():
    db = get_db()
    user = current_user()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name:
            db.execute(
                "INSERT INTO shopping_items (household_id, name) VALUES (?, ?)",
                (user["household_id"], name),
            )
            db.commit()
            flash(f"{name} added to the shopping list.")
        return redirect(url_for("shopping"))
    items = db.execute(
        "SELECT * FROM shopping_items WHERE household_id = ? "
        "ORDER BY purchased ASC, name ASC",
        (user["household_id"],),
    ).fetchall()
    return render_template("shopping.html", user=user, items=items)


@app.route("/shopping/<int:item_id>/<action>", methods=["POST"])
@login_required
def shopping_action(item_id, action):
    db = get_db()
    user = current_user()
    if action == "toggle":
        db.execute(
            "UPDATE shopping_items SET purchased = CASE WHEN purchased = 0 THEN 1 ELSE 0 END "
            "WHERE id = ? AND household_id = ?",
            (item_id, user["household_id"]),
        )
    elif action == "delete":
        db.execute(
            "DELETE FROM shopping_items WHERE id = ? AND household_id = ?",
            (item_id, user["household_id"]),
        )
    db.commit()
    return redirect(url_for("shopping"))


@app.route("/waste", methods=["GET", "POST"])
@login_required
def waste():
    db = get_db()
    user = current_user()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        cost = request.form.get("estimated_cost", "0").strip() or "0"
        discarded_date = request.form.get("discarded_date", "").strip() or date.today().isoformat()
        reason = request.form.get("reason", "").strip()
        if name:
            try:
                cost_value = float(cost)
            except ValueError:
                cost_value = 0
            db.execute(
                "INSERT INTO waste_records "
                "(household_id, name, estimated_cost, discarded_date, reason) "
                "VALUES (?, ?, ?, ?, ?)",
                (user["household_id"], name, cost_value, discarded_date, reason),
            )
            db.commit()
            flash("Waste record saved.")
        return redirect(url_for("waste"))

    records = db.execute(
        "SELECT * FROM waste_records WHERE household_id = ? "
        "ORDER BY discarded_date DESC, id DESC",
        (user["household_id"],),
    ).fetchall()
    summary = db.execute(
        "SELECT COALESCE(SUM(estimated_cost), 0) AS total, COUNT(*) AS count "
        "FROM waste_records WHERE household_id = ?",
        (user["household_id"],),
    ).fetchone()
    return render_template("waste.html", user=user, records=records, summary=summary)


@app.route("/household")
@login_required
def household():
    db = get_db()
    user = current_user()
    members = db.execute(
        "SELECT u.name, u.email, hm.role FROM household_members hm "
        "JOIN users u ON u.id = hm.user_id WHERE hm.household_id = ?",
        (user["household_id"],),
    ).fetchall()
    return render_template("household.html", user=user, members=members)


if __name__ == "__main__":
    if not os.path.exists(DATABASE):
        with app.app_context():
            init_db()
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5001")),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
