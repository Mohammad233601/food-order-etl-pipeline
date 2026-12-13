#!/usr/bin/env python3
"""
live_simulator.py
─────────────────
Simulates a live food-ordering system so dashboards have data that changes
while you watch them (e.g. Power BI in DirectQuery mode with automatic page
refresh).

It sends about --rate orders per minute (default 10), one at a time with random
gaps between them like real traffic. For each order it:
  1. makes a new order, timestamped "now"
  2. loads them into food_order_staging.stg_orders
  3. calls sp_run_full_etl to push them into the warehouse

Orders reuse customers already in dim_customers, plus an occasional brand-new
customer, and continue the order_id sequence from the highest one already loaded.

Usage:
    python scripts/live_simulator.py                 # ~10 orders per minute, until Ctrl+C
    python scripts/live_simulator.py --rate 30       # ~30 orders per minute
    python scripts/live_simulator.py --ticks 3       # stop after 3 orders/batches
    python scripts/live_simulator.py --interval 5 --max-batch 20   # fixed batches instead of --rate
"""

import argparse
import logging
import random
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))
sys.path.insert(0, str(ROOT / "scripts"))

from config import STAGING_DB, WAREHOUSE_DB          # noqa: E402
from load_staging import get_connection, load_to_staging  # noqa: E402
from transform import run_transformations            # noqa: E402
import generate_data as gen                          # noqa: E402  (reuse menus, drivers, names)

random.seed()  # generate_data seeds 42 on import; live data should differ every run

logger = logging.getLogger("live_simulator")
SOURCE = "live_simulator"


def ensure_dim_date(conn, days_ahead: int = 1):
    """dim_date was only populated for 2024-2025. fact_orders has a foreign key
    to it, so make sure today (and tomorrow, for late deliveries) exist."""
    cur = conn.cursor()
    for offset in range(days_ahead + 1):
        cur.execute(f"""
            INSERT IGNORE INTO {WAREHOUSE_DB}.dim_date
            SELECT DATE_FORMAT(d, '%Y%m%d'), d, DAYNAME(d), DAYOFWEEK(d), WEEK(d),
                   MONTH(d), MONTHNAME(d), QUARTER(d), YEAR(d),
                   IF(DAYOFWEEK(d) IN (1, 7), 1, 0)
            FROM (SELECT CURDATE() + INTERVAL %s DAY AS d) x
        """, (offset,))
    conn.commit()
    cur.close()


def next_order_id(conn) -> int:
    cur = conn.cursor()
    cur.execute(f"SELECT COALESCE(MAX(CAST(order_id AS UNSIGNED)), 1000) FROM {STAGING_DB}.stg_orders")
    (max_id,) = cur.fetchone()
    cur.close()
    return int(max_id) + 1


def existing_customers(conn) -> list:
    cur = conn.cursor()
    cur.execute(f"SELECT customer_name, customer_email, customer_phone FROM {WAREHOUSE_DB}.dim_customers")
    rows = cur.fetchall()
    cur.close()
    return rows


def random_address() -> str:
    return f"{random.randint(1, 9999)} {random.choice(gen.STREETS)}, {random.choice(gen.CITIES)}"


def make_live_order(order_id: int, customers: list, new_customer_rate: float) -> dict:
    if not customers or random.random() < new_customer_rate:
        first, last = random.choice(gen.FIRST_NAMES), random.choice(gen.LAST_NAMES)
        customer = (f"{first} {last}",
                    f"{first.lower()}.{last.lower()}.live{order_id}@email.com",
                    f"555-{random.randint(200, 999)}-{order_id % 100000:05d}")
        customers.append(customer)
    else:
        customer = random.choice(customers)

    restaurant_name, restaurant_city = random.choice(gen.RESTAURANTS)
    food_item, category, unit_price = random.choice(gen.MENU[restaurant_name])
    quantity = random.randint(1, 4)
    status = random.choice(gen.STATUSES)
    order_dt = datetime.now().replace(microsecond=0)

    delivered = status == "Delivered"
    delivery_dt = order_dt + timedelta(minutes=random.randint(25, 75)) if delivered else None

    return {
        "order_id":         str(order_id),
        "customer_name":    customer[0],
        "customer_email":   customer[1],
        "customer_phone":   customer[2],
        "restaurant_name":  restaurant_name,
        "restaurant_city":  restaurant_city,
        "food_item":        food_item,
        "category":         category,
        "quantity":         quantity,
        "unit_price":       unit_price,
        "total_amount":     round(quantity * unit_price, 2),
        "order_date":       order_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "delivery_date":    delivery_dt.strftime("%Y-%m-%d %H:%M:%S") if delivered else "",
        "order_status":     status,
        "payment_method":   random.choice(gen.PAYMENT_METHODS),
        "delivery_address": random_address(),
        "driver_name":      random.choice(gen.DRIVERS[restaurant_city]) if delivered else "",
        "rating":           random.choice([3, 4, 4, 5, 5, 5]) if delivered else "",
    }


def run(rate: float, interval, min_batch: int, max_batch: int, ticks: int, new_customer_rate: float):
    """rate mode (interval is None): one order per tick, random gaps averaging 60/rate seconds.
    batch mode: min_batch..max_batch orders every `interval` seconds."""
    conn = get_connection()
    ensure_dim_date(conn)
    order_id = next_order_id(conn)
    customers = existing_customers(conn)
    conn.close()
    logger.info(f"Live simulator started: next order_id={order_id}, "
                f"{len(customers)} known customers, "
                + (f"~{rate:g} orders/minute." if interval is None
                   else f"{min_batch}-{max_batch} orders every {interval}s.")
                + " Ctrl+C to stop.")

    tick = 0
    total = 0
    try:
        while ticks == 0 or tick < ticks:
            tick += 1
            conn = get_connection()
            ensure_dim_date(conn)  # cheap; keeps working across midnight
            conn.close()

            batch = [make_live_order(order_id + i, customers, new_customer_rate)
                     for i in range(1 if interval is None else random.randint(min_batch, max_batch))]
            order_id += len(batch)

            loaded = load_to_staging(batch, source_file=SOURCE)
            ok = run_transformations()
            total += loaded
            revenue = sum(o["total_amount"] for o in batch)
            logger.info(f"[tick {tick}] +{loaded} orders (${revenue:,.2f}) → warehouse "
                        f"{'OK' if ok else 'FAILED'}  | total this session: {total}")

            if ticks == 0 or tick < ticks:
                # rate mode: exponential gaps (a Poisson process) averaging 60/rate s, capped so it never stalls
                time.sleep(interval if interval is not None
                           else min(random.expovariate(rate / 60), 4 * 60 / rate))
    except KeyboardInterrupt:
        logger.info(f"Stopped. {total} live orders added this session.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    # The ETL modules log every step; keep the console readable.
    for noisy in ("load_staging", "transform", "mysql.connector"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    p = argparse.ArgumentParser(description="Stream fake live orders into the warehouse")
    p.add_argument("--rate", type=float, default=10, help="Average orders per minute (default 10)")
    p.add_argument("--interval", type=float, default=None,
                   help="Use fixed batches every N seconds instead of --rate")
    p.add_argument("--min-batch", type=int, default=1, help="Min orders per batch (default 1)")
    p.add_argument("--max-batch", type=int, default=5, help="Max orders per batch (default 5)")
    p.add_argument("--ticks", type=int, default=0, help="Stop after N batches (default 0 = run forever)")
    p.add_argument("--new-customer-rate", type=float, default=0.1,
                   help="Share of orders from brand-new customers (default 0.1)")
    a = p.parse_args()
    if a.rate <= 0:
        p.error("--rate must be greater than 0")
    run(a.rate, a.interval, a.min_batch, max(a.min_batch, a.max_batch), a.ticks, a.new_customer_rate)
