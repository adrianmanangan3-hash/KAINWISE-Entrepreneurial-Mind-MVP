import os
from datetime import date, timedelta

from app import app, get_db, init_db
from werkzeug.security import generate_password_hash


with app.app_context():
    if not os.path.exists("kainwise.db"):
        init_db()

    db = get_db()
    db.execute("DELETE FROM waste_records")
    db.execute("DELETE FROM shopping_items")
    db.execute("DELETE FROM leftovers")
    db.execute("DELETE FROM food_items")
    db.execute("DELETE FROM household_members")
    db.execute("DELETE FROM households")
    db.execute("DELETE FROM users")

    cursor = db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Demo User", "demo@kainwise.ph", generate_password_hash("demo123")),
    )
    user_id = cursor.lastrowid
    household = db.execute(
        "INSERT INTO households (name, owner_id) VALUES (?, ?)",
        ("Santos Household", user_id),
    )
    household_id = household.lastrowid
    db.execute(
        "INSERT INTO household_members (household_id, user_id, role) VALUES (?, ?, 'owner')",
        (household_id, user_id),
    )

    today = date.today()
    inventory = [
        ("Milk", "1 liter", "Refrigerator", today - timedelta(days=1), today + timedelta(days=2), 1),
        ("Fresh spinach", "1 bunch", "Refrigerator", today - timedelta(days=2), today + timedelta(days=3), 1),
        ("Whole wheat bread", "1 loaf", "Pantry", today - timedelta(days=3), today + timedelta(days=4), 0),
        ("Chicken breast", "2 kg", "Freezer", today - timedelta(days=5), today + timedelta(days=30), 0),
        ("Rice", "5 kg", "Pantry", today - timedelta(days=20), None, 0),
    ]
    db.executemany(
        "INSERT INTO food_items "
        "(household_id, name, quantity, location, purchase_date, expiration_date, priority) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(household_id, name, quantity, location, purchase.isoformat(),
          expiration.isoformat() if expiration else None, priority)
         for name, quantity, location, purchase, expiration, priority in inventory],
    )
    db.executemany(
        "INSERT INTO shopping_items (household_id, name) VALUES (?, ?)",
        [(household_id, "Eggs"), (household_id, "Tomatoes"), (household_id, "Cooking oil")],
    )
    db.execute(
        "INSERT INTO leftovers (household_id, name, quantity, stored_date) VALUES (?, ?, ?, ?)",
        (household_id, "Chicken adobo", "2 servings", today.isoformat()),
    )
    db.execute(
        "INSERT INTO waste_records "
        "(household_id, name, estimated_cost, discarded_date, reason) "
        "VALUES (?, ?, ?, ?, ?)",
        (household_id, "Spinach", 75.00, (today - timedelta(days=2)).isoformat(), "Spoiled"),
    )
    db.commit()

print("Seed data created.")
print("Demo login: demo@kainwise.ph")
print("Password: demo123")
