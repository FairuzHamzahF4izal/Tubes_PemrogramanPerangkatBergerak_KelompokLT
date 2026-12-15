import json
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import Flask, g, jsonify, request

DB_PATH = Path(__file__).with_name("warung.db")
ORDER_STATUSES = {"confirmed", "preparing", "delivering", "completed"}
PAYMENT_STATUSES = {"pending", "success", "failed", "expired", "awaitingCashPayment"}

app = Flask(__name__)


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                customer_name TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                customer_address TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                items TEXT NOT NULL,
                total INTEGER NOT NULL,
                payment_method TEXT NOT NULL,
                payment_status TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'confirmed',
                created_at TEXT NOT NULL
            )"""
        )


def to_dict(row):
    order = dict(row)
    order["items"] = json.loads(order["items"])
    return order


@app.after_request
def cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return response


@app.get("/api/orders")
def list_orders():
    rows = db().execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()
    return jsonify([to_dict(r) for r in rows])


@app.get("/api/orders/<order_id>")
def get_order(order_id):
    row = db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        return jsonify(error="Pesanan tidak ditemukan"), 404
    return jsonify(to_dict(row))


@app.post("/api/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    required = ["id", "customer_name", "customer_phone", "customer_address",
                "items", "total", "payment_method", "payment_status"]
    missing = [f for f in required if data.get(f) in (None, "", [])]
    if missing:
        return jsonify(error=f"Field wajib: {', '.join(missing)}"), 400
    try:
        total = int(data["total"])
    except (TypeError, ValueError):
        return jsonify(error="Total harus angka"), 400
    try:
        db().execute(
            """INSERT INTO orders (id, customer_name, customer_phone,
               customer_address, note, items, total, payment_method,
               payment_status, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'confirmed', ?)""",
            (data["id"], data["customer_name"], data["customer_phone"],
             data["customer_address"], data.get("note", ""),
             json.dumps(data["items"]), total,
             data["payment_method"], data["payment_status"],
             datetime.now().isoformat(timespec="seconds")),
        )
        db().commit()
    except sqlite3.IntegrityError:
        return jsonify(error="ID pesanan sudah ada"), 409
    return get_order(data["id"]), 201


@app.put("/api/orders/<order_id>")
def update_order(order_id):
    data = request.get_json(silent=True) or {}
    changes = {}
    if "status" in data:
        if data["status"] not in ORDER_STATUSES:
            return jsonify(error="Status tidak valid"), 400
        changes["status"] = data["status"]
    if "payment_status" in data:
        if data["payment_status"] not in PAYMENT_STATUSES:
            return jsonify(error="Status pembayaran tidak valid"), 400
        changes["payment_status"] = data["payment_status"]
    if not changes:
        return jsonify(error="Tidak ada data yang diubah"), 400
    sets = ", ".join(f"{column} = ?" for column in changes)
    cur = db().execute(f"UPDATE orders SET {sets} WHERE id = ?",
                       (*changes.values(), order_id))
    db().commit()
    if cur.rowcount == 0:
        return jsonify(error="Pesanan tidak ditemukan"), 404
    return get_order(order_id)


@app.delete("/api/orders/<order_id>")
def delete_order(order_id):
    cur = db().execute("DELETE FROM orders WHERE id = ?", (order_id,))
    db().commit()
    if cur.rowcount == 0:
        return jsonify(error="Pesanan tidak ditemukan"), 404
    return "", 204


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
