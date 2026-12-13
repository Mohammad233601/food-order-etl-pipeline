#!/usr/bin/env python3
"""
server.py — serves the HTML dashboard and a small JSON API over the MySQL warehouse.

    python dashboard/server.py            # http://127.0.0.1:8050
    python dashboard/server.py --port 9000

Endpoints
  /                      → redirects to /dashboard/index.html
  /api/health            → {"ok": true}
  /api/orders?after_id=N → warehouse orders with order_id > N (all orders when N is 0)

The dashboard polls /api/orders with the highest order_id it has seen, so it picks
up new orders (e.g. from scripts/live_simulator.py) within a few seconds. When this
server isn't running, the dashboard falls back to reading the raw CSV.

Uses only the standard library plus mysql-connector-python (already a project dependency).
"""

import argparse
import json
import sys
from datetime import date, datetime
from decimal import Decimal
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))

import mysql.connector                       # noqa: E402
from config import DB_CONFIG, STAGING_DB, WAREHOUSE_DB  # noqa: E402

# fact_orders only stores the order *date*; the exact order/delivery times live in
# staging. Fetch the two separately and merge in Python: staging has no index on
# order_id, so joining it in SQL is very slow. Staging can hold several rows per
# order_id; the latest one (highest stg_id) wins.
FACT_SQL = f"""
SELECT
    f.source_order_id                 AS order_id,
    c.customer_name, c.customer_email,
    r.restaurant_name, r.restaurant_city,
    i.food_item, i.category,
    f.quantity, f.unit_price, f.total_amount,
    DATE_FORMAT(d.full_date, '%Y-%m-%d 00:00:00') AS order_date,
    ''                                AS delivery_date,
    f.order_status, f.payment_method, f.driver_name, f.rating
FROM {WAREHOUSE_DB}.fact_orders f
JOIN {WAREHOUSE_DB}.dim_customers   c ON c.customer_key   = f.customer_key
JOIN {WAREHOUSE_DB}.dim_restaurants r ON r.restaurant_key = f.restaurant_key
JOIN {WAREHOUSE_DB}.dim_food_items  i ON i.food_item_key  = f.food_item_key
LEFT JOIN {WAREHOUSE_DB}.dim_date   d ON d.date_key       = f.order_date_key
WHERE CAST(f.source_order_id AS UNSIGNED) > %s
ORDER BY CAST(f.source_order_id AS UNSIGNED)
"""

TIMES_SQL = f"""
SELECT order_id, order_date, delivery_date
FROM {STAGING_DB}.stg_orders
WHERE CAST(order_id AS UNSIGNED) > %s
ORDER BY stg_id
"""


def to_json(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return value


def fetch_orders(after_id: int) -> list:
    conn = mysql.connector.connect(**DB_CONFIG)
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(FACT_SQL, (after_id,))
        rows = [{k: to_json(v) for k, v in row.items()} for row in cur.fetchall()]
        cur.execute(TIMES_SQL, (after_id,))
        times = {t["order_id"]: t for t in cur.fetchall()}  # later rows overwrite earlier ones
        cur.close()
        for row in rows:
            t = times.get(row["order_id"])
            if t and t["order_date"]:
                row["order_date"] = to_json(t["order_date"])
                row["delivery_date"] = to_json(t["delivery_date"]) or ""
        return rows
    finally:
        conn.close()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # keep the console quiet except for errors
        if args and str(args[1]).startswith(("4", "5")):
            super().log_message(fmt, *args)

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self.send_response(302)
            self.send_header("Location", "/dashboard/index.html")
            self.end_headers()
            return
        if url.path == "/api/health":
            return self.send_json({"ok": True})
        if url.path == "/api/orders":
            try:
                after_id = int(parse_qs(url.query).get("after_id", ["0"])[0])
            except ValueError:
                return self.send_json({"error": "after_id must be an integer"}, 400)
            try:
                rows = fetch_orders(after_id)
            except mysql.connector.Error as e:
                return self.send_json({"error": f"MySQL error: {e.msg}"}, 503)
            return self.send_json({"orders": rows, "server_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
        return super().do_GET()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Serve the food order dashboard with a live MySQL API")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8050)
    a = p.parse_args()
    httpd = ThreadingHTTPServer((a.host, a.port), partial(Handler, directory=str(ROOT)))
    print(f"Dashboard: http://{a.host}:{a.port}/dashboard/index.html  (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
