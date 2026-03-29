"""
Personal Finance Tracker - Backend API
A Flask REST API for tracking income, expenses, and generating financial reports.

Author: Muhammad Saboor
Project: Personal Finance Tracker
"""

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import sqlite3
import os
from datetime import datetime, timedelta
import json

app = Flask(__name__)
CORS(app)

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "finance.db")


def get_db():
    """Get database connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize database tables."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            icon TEXT DEFAULT '💰',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL CHECK(amount > 0),
            description TEXT NOT NULL,
            category_id INTEGER NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            date TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL UNIQUE,
            monthly_limit REAL NOT NULL CHECK(monthly_limit > 0),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
        CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type);
        CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category_id);
    """)

    # Seed default categories
    default_categories = [
        ("Salary", "income", "💼"), ("Freelance", "income", "💻"),
        ("Investment", "income", "📈"), ("Other Income", "income", "💵"),
        ("Food & Dining", "expense", "🍔"), ("Rent & Housing", "expense", "🏠"),
        ("Transport", "expense", "🚗"), ("Utilities", "expense", "⚡"),
        ("Entertainment", "expense", "🎬"), ("Shopping", "expense", "🛒"),
        ("Health", "expense", "🏥"), ("Education", "expense", "📚"),
        ("Subscriptions", "expense", "📱"), ("Other Expense", "expense", "📦"),
    ]

    for name, type_, icon in default_categories:
        cursor.execute(
            "INSERT OR IGNORE INTO categories (name, type, icon) VALUES (?, ?, ?)",
            (name, type_, icon),
        )

    # Seed sample data
    count = cursor.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    if count == 0:
        seed_sample_data(cursor)

    conn.commit()
    conn.close()


def seed_sample_data(cursor):
    """Add realistic sample transactions for demonstration."""
    import random
    random.seed(42)

    # Get category IDs
    categories = cursor.execute("SELECT id, name, type FROM categories").fetchall()
    income_cats = [c for c in categories if c["type"] == "income"]
    expense_cats = [c for c in categories if c["type"] == "expense"]

    sample_expenses = {
        "Food & Dining": [("Groceries", 85), ("Uber Eats", 32), ("Coffee", 6), ("Lunch", 15), ("Restaurant dinner", 65)],
        "Rent & Housing": [("Monthly rent", 1400), ("Home insurance", 120)],
        "Transport": [("Myki top-up", 50), ("Petrol", 70), ("Uber ride", 25), ("Car service", 350)],
        "Utilities": [("Electricity bill", 120), ("Internet bill", 79), ("Water bill", 45), ("Gas bill", 55)],
        "Entertainment": [("Netflix", 17), ("Spotify", 12), ("Movie tickets", 28), ("Concert tickets", 95)],
        "Shopping": [("Clothing", 80), ("Electronics", 250), ("Home supplies", 45)],
        "Health": [("Gym membership", 60), ("Doctor visit", 85), ("Pharmacy", 30)],
        "Education": [("Textbooks", 120), ("Online course", 49), ("Uni fees", 3500)],
        "Subscriptions": [("Adobe CC", 55), ("iCloud", 4), ("ChatGPT Plus", 30)],
    }

    # Generate 6 months of transactions
    for month_offset in range(6):
        month_date = datetime.now() - timedelta(days=30 * month_offset)

        # Income
        salary_cat = next(c for c in income_cats if c["name"] == "Salary")
        cursor.execute(
            "INSERT INTO transactions (amount, description, category_id, type, date) VALUES (?, ?, ?, ?, ?)",
            (3200 + random.randint(-200, 200), "Part-time salary", salary_cat["id"], "income",
             month_date.replace(day=15).strftime("%Y-%m-%d")),
        )

        if random.random() > 0.5:
            freelance_cat = next(c for c in income_cats if c["name"] == "Freelance")
            cursor.execute(
                "INSERT INTO transactions (amount, description, category_id, type, date) VALUES (?, ?, ?, ?, ?)",
                (random.choice([200, 350, 500, 750]), "Freelance web project", freelance_cat["id"], "income",
                 month_date.replace(day=random.randint(1, 28)).strftime("%Y-%m-%d")),
            )

        # Expenses
        for cat_name, items in sample_expenses.items():
            cat = next((c for c in expense_cats if c["name"] == cat_name), None)
            if not cat:
                continue
            # Pick 1-3 random expenses per category per month
            num_expenses = random.randint(1, min(3, len(items)))
            for desc, base_amount in random.sample(items, num_expenses):
                amount = base_amount * random.uniform(0.8, 1.2)
                day = random.randint(1, 28)
                cursor.execute(
                    "INSERT INTO transactions (amount, description, category_id, type, date) VALUES (?, ?, ?, ?, ?)",
                    (round(amount, 2), desc, cat["id"], "expense",
                     month_date.replace(day=day).strftime("%Y-%m-%d")),
                )


# ── API Routes ────────────────────────────────────────────────────────────────

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "message": "Personal Finance Tracker API is running"})


# ── Categories ────────────────────────────────────────────────────────────────

@app.route("/api/categories", methods=["GET"])
def get_categories():
    conn = get_db()
    cats = conn.execute("SELECT * FROM categories ORDER BY type, name").fetchall()
    conn.close()
    return jsonify([dict(c) for c in cats])


@app.route("/api/categories", methods=["POST"])
def create_category():
    data = request.json
    if not data or not data.get("name") or not data.get("type"):
        return jsonify({"error": "name and type are required"}), 400

    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO categories (name, type, icon) VALUES (?, ?, ?)",
            (data["name"], data["type"], data.get("icon", "💰")),
        )
        conn.commit()
        return jsonify({"message": "Category created"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Category already exists"}), 409
    finally:
        conn.close()


# ── Transactions ──────────────────────────────────────────────────────────────

@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    conn = get_db()
    limit = request.args.get("limit", 50, type=int)
    offset = request.args.get("offset", 0, type=int)
    type_filter = request.args.get("type")
    month = request.args.get("month")  # YYYY-MM format

    query = """
        SELECT t.*, c.name as category_name, c.icon as category_icon
        FROM transactions t
        JOIN categories c ON t.category_id = c.id
        WHERE 1=1
    """
    params = []

    if type_filter:
        query += " AND t.type = ?"
        params.append(type_filter)
    if month:
        query += " AND t.date LIKE ?"
        params.append(f"{month}%")

    query += " ORDER BY t.date DESC, t.id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    transactions = conn.execute(query, params).fetchall()
    total = conn.execute(
        "SELECT COUNT(*) FROM transactions" +
        (" WHERE type = ?" if type_filter else "") +
        (" WHERE date LIKE ?" if month and not type_filter else "") +
        (" AND date LIKE ?" if month and type_filter else ""),
        ([type_filter] if type_filter else []) + ([f"{month}%"] if month else [])
    ).fetchone()[0]

    conn.close()
    return jsonify({"transactions": [dict(t) for t in transactions], "total": total})


@app.route("/api/transactions", methods=["POST"])
def create_transaction():
    data = request.json
    required = ["amount", "description", "category_id", "type", "date"]
    if not data or not all(data.get(f) for f in required):
        return jsonify({"error": f"Required fields: {', '.join(required)}"}), 400

    conn = get_db()
    try:
        cursor = conn.execute(
            "INSERT INTO transactions (amount, description, category_id, type, date) VALUES (?, ?, ?, ?, ?)",
            (float(data["amount"]), data["description"], int(data["category_id"]), data["type"], data["date"]),
        )
        conn.commit()
        return jsonify({"message": "Transaction created", "id": cursor.lastrowid}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()


@app.route("/api/transactions/<int:id>", methods=["DELETE"])
def delete_transaction(id):
    conn = get_db()
    conn.execute("DELETE FROM transactions WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Transaction deleted"})


# ── Dashboard / Analytics ─────────────────────────────────────────────────────

@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    conn = get_db()
    month = request.args.get("month", datetime.now().strftime("%Y-%m"))

    # Monthly totals
    income = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type='income' AND date LIKE ?",
        (f"{month}%",)
    ).fetchone()[0]

    expenses = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type='expense' AND date LIKE ?",
        (f"{month}%",)
    ).fetchone()[0]

    # Spending by category
    by_category = conn.execute("""
        SELECT c.name, c.icon, SUM(t.amount) as total, COUNT(*) as count
        FROM transactions t JOIN categories c ON t.category_id = c.id
        WHERE t.type = 'expense' AND t.date LIKE ?
        GROUP BY c.name ORDER BY total DESC
    """, (f"{month}%",)).fetchall()

    # Last 6 months trend
    trends = conn.execute("""
        SELECT strftime('%Y-%m', date) as month,
               SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income,
               SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expenses
        FROM transactions
        GROUP BY month ORDER BY month DESC LIMIT 6
    """).fetchall()

    # Recent transactions
    recent = conn.execute("""
        SELECT t.*, c.name as category_name, c.icon as category_icon
        FROM transactions t JOIN categories c ON t.category_id = c.id
        ORDER BY t.date DESC, t.id DESC LIMIT 10
    """).fetchall()

    # Top expense
    top_expense = conn.execute("""
        SELECT description, amount, date FROM transactions
        WHERE type='expense' AND date LIKE ?
        ORDER BY amount DESC LIMIT 1
    """, (f"{month}%",)).fetchone()

    conn.close()

    return jsonify({
        "month": month,
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "balance": round(income - expenses, 2),
        "savings_rate": round((income - expenses) / income * 100, 1) if income > 0 else 0,
        "by_category": [dict(c) for c in by_category],
        "trends": [dict(t) for t in reversed(list(trends))],
        "recent_transactions": [dict(t) for t in recent],
        "top_expense": dict(top_expense) if top_expense else None,
    })


@app.route("/api/dashboard/yearly", methods=["GET"])
def get_yearly():
    conn = get_db()
    year = request.args.get("year", datetime.now().strftime("%Y"))

    monthly = conn.execute("""
        SELECT strftime('%Y-%m', date) as month,
               SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income,
               SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expenses
        FROM transactions WHERE strftime('%Y', date) = ?
        GROUP BY month ORDER BY month
    """, (year,)).fetchall()

    conn.close()
    return jsonify({"year": year, "monthly": [dict(m) for m in monthly]})


# ── Budgets ───────────────────────────────────────────────────────────────────

@app.route("/api/budgets", methods=["GET"])
def get_budgets():
    conn = get_db()
    month = request.args.get("month", datetime.now().strftime("%Y-%m"))

    budgets = conn.execute("""
        SELECT b.*, c.name as category_name, c.icon as category_icon,
               COALESCE(SUM(t.amount), 0) as spent
        FROM budgets b
        JOIN categories c ON b.category_id = c.id
        LEFT JOIN transactions t ON t.category_id = b.category_id
            AND t.type = 'expense' AND t.date LIKE ?
        GROUP BY b.id
    """, (f"{month}%",)).fetchall()

    conn.close()
    return jsonify([dict(b) for b in budgets])


@app.route("/api/budgets", methods=["POST"])
def create_budget():
    data = request.json
    if not data or not data.get("category_id") or not data.get("monthly_limit"):
        return jsonify({"error": "category_id and monthly_limit required"}), 400

    conn = get_db()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO budgets (category_id, monthly_limit) VALUES (?, ?)",
            (int(data["category_id"]), float(data["monthly_limit"])),
        )
        conn.commit()
        return jsonify({"message": "Budget set"}), 201
    finally:
        conn.close()


# ── CSV Import ────────────────────────────────────────────────────────────────

@app.route("/api/import/csv", methods=["POST"])
def import_csv():
    """Import transactions from CSV file."""
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    import csv
    import io

    file = request.files["file"]
    content = file.read().decode("utf-8")
    reader = csv.DictReader(io.StringIO(content))

    conn = get_db()
    imported = 0
    errors = []

    for i, row in enumerate(reader):
        try:
            # Try to match category by name
            cat = conn.execute(
                "SELECT id FROM categories WHERE name = ?", (row.get("category", ""),)
            ).fetchone()

            if not cat:
                cat = conn.execute(
                    "SELECT id FROM categories WHERE name = ?",
                    ("Other Expense" if row.get("type") == "expense" else "Other Income",)
                ).fetchone()

            conn.execute(
                "INSERT INTO transactions (amount, description, category_id, type, date) VALUES (?, ?, ?, ?, ?)",
                (abs(float(row["amount"])), row.get("description", "Imported"), cat["id"],
                 row.get("type", "expense"), row.get("date", datetime.now().strftime("%Y-%m-%d"))),
            )
            imported += 1
        except Exception as e:
            errors.append(f"Row {i+1}: {str(e)}")

    conn.commit()
    conn.close()
    return jsonify({"imported": imported, "errors": errors})


# ── Run Server ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    print("Finance Tracker API running on http://localhost:5000")
    app.run(debug=True, port=5000)
