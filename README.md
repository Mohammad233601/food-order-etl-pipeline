# 🍕 Food Order ETL Pipeline

<div align="center">

![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Dashboard-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-20%20Passing-brightgreen?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

**A production-style, end-to-end data engineering pipeline for food delivery analytics.**

[Live Dashboard](#-dashboard-preview) · [Architecture](#-architecture) · [Setup](#-quick-start) · [Tech Stack](#-tech-stack)

> ⚡ **Now with a live dashboard:** a simulator streams new orders into MySQL and the browser dashboard updates every 5 seconds.

</div>

---

## 📌 What This Project Demonstrates

This project models the kind of ETL workflow a food delivery business uses to move raw order data from ingestion through to business intelligence dashboards. It runs on 20,000 simulated orders (from 20,000 customers) plus a live order stream, so you can clone it and see every layer working in a few minutes.

![Live food order analytics dashboard](docs/dashboard.png)

<details>
<summary>📸 See the full dashboard</summary>

![Full live dashboard: KPIs, live order feed, orders per minute, revenue trends, heatmap, top items and customers](docs/dashboard-full.png)

</details>

Key skills demonstrated:

- **Staging → Warehouse architecture** (industry-standard two-layer design)
- **MySQL Stored Procedures** for scalable, reusable transformation logic
- **Star Schema** data warehouse design (`fact_orders` + 4 dimension tables)
- **Idempotent pipeline** — safe to re-run; never creates duplicate data
- **ETL Job Logging** — every run is audited in `etl_job_log`
- **Python ETL orchestration** with structured logging
- **Unit testing** with 20 automated data quality tests
- **CI/CD** via GitHub Actions
- **Interactive HTML Dashboard** — viewable without any BI tool
- **Live streaming** — simulated real-time orders, a JSON API over the warehouse, and auto-updating visuals
- **Power BI DirectQuery** — live Power BI report with automatic page refresh

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                     FOOD ORDER ETL PIPELINE                         │
│                                                                     │
│  ┌──────────┐    ┌──────────┐    ┌─────────────────────────────┐   │
│  │          │    │          │    │   food_order_staging (MySQL) │   │
│  │  CSV /   │───▶│ extract  │───▶│   ┌─────────────────────┐   │   │
│  │  Source  │    │  .py     │    │   │ stg_orders          │   │   │
│  │          │    │          │    │   │ etl_job_log         │   │   │
│  └──────────┘    └──────────┘    │   └─────────────────────┘   │   │
│                                  └──────────────┬──────────────┘   │
│                                                 │                   │
│                                  Stored Procedures (sp_run_full_etl)│
│                                                 │                   │
│                                  ┌──────────────▼──────────────┐   │
│                                  │  food_order_warehouse (MySQL)│   │
│                                  │  ┌──────────────────────┐   │   │
│                                  │  │  fact_orders         │   │   │
│                                  │  ├──────────────────────┤   │   │
│                                  │  │  dim_customers       │   │   │
│                                  │  │  dim_restaurants     │   │   │
│                                  │  │  dim_food_items      │   │   │
│                                  │  │  dim_date            │   │   │
│                                  │  └──────────────────────┘   │   │
│                                  └──────────────┬──────────────┘   │
│                                                 │                   │
│                                  ┌──────────────▼──────────────┐   │
│                                  │  Power BI / HTML Dashboard   │   │
│                                  │  Revenue · Orders · Ratings  │   │
│                                  └─────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
Food-order-ETL-pipeline/
│
├── data/
│   └── raw/
│       └── food_orders_raw.csv        ← 20,000 simulated food orders
│
├── sql/
│   ├── 01_create_staging_db.sql       ← Staging tables + etl_job_log
│   ├── 02_create_warehouse_db.sql     ← Star schema + dim_date population
│   ├── 03_stored_procedures.sql       ← 5 stored procedures (upsert logic)
│   └── 04_sample_queries.sql          ← Business analytics queries
│
├── etl/
│   ├── config.py                      ← DB connection settings
│   ├── extract.py                     ← Read raw CSV → list of dicts
│   ├── load_staging.py                ← Insert into stg_orders (skip duplicates)
│   ├── transform.py                   ← Call sp_run_full_etl via Python
│   ├── pipeline.py                    ← 🚀 Main runner — orchestrates everything
│   └── requirements.txt              ← mysql-connector-python, python-dotenv
│
├── scripts/
│   ├── generate_data.py              ← Generate N fake orders / customers (seed-reproducible)
│   └── live_simulator.py             ← Stream ~10 live orders per minute into MySQL
│
├── tests/
│   └── test_extract.py               ← 20 unit tests (data quality + module)
│
├── dashboard/
│   ├── index.html                    ← Interactive, live analytics dashboard (no BI tool!)
│   └── server.py                     ← Serves the dashboard + JSON API over the warehouse
│
├── powerbi/
│   └── POWERBI_GUIDE.md              ← Power BI guide (Import + live DirectQuery)
│
├── .github/
│   └── workflows/
│       └── ci.yml                    ← GitHub Actions CI (runs on every push)
│
├── Makefile                          ← make install / run / test / generate / live / dashboard
└── README.md
```

---

## ⚡ Quick Start

### Prerequisites

| Tool | Version | Download |
|------|---------|----------|
| MySQL | 8.0+ | [mysql.com](https://dev.mysql.com/downloads/mysql/) |
| Python | 3.8+ | [python.org](https://www.python.org/downloads/) |
| Power BI Desktop *(optional)* | Latest | [powerbi.microsoft.com](https://powerbi.microsoft.com/desktop) |

---

### 1 · Clone the repository

```bash
git clone https://github.com/Mohammad233601/food-order-etl-pipeline.git
cd food-order-etl-pipeline
```

### 2 · Install Python dependencies

```bash
make install
# or manually: pip install -r etl/requirements.txt
```

### 3 · Configure your MySQL connection

Create `etl/config_local.py` (it is in `.gitignore`, so your password is never committed):

```python
DB_CONFIG = {"password": "yourpassword"}   # also accepts host, port, user
```

Or set environment variables instead: `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`.

### 4 · Set up the databases

Run these SQL files **in order** in MySQL Workbench (File → Open SQL Script → ⚡ Execute):

```
sql/01_create_staging_db.sql     →  Creates food_order_staging
sql/02_create_warehouse_db.sql   →  Creates food_order_warehouse (star schema)
sql/03_stored_procedures.sql     →  Creates 5 transformation procedures
```

### 5 · Run the ETL pipeline

```bash
make run
# or: cd etl && python pipeline.py
```

Expected output:
```
============================================================
  FOOD ORDER ETL PIPELINE — STARTING
============================================================
STEP 1: Extracting data from CSV...
  ✓ Extracted 200 rows
STEP 2: Loading data into staging database...
  ✓ 200 new rows loaded into stg_orders
  ✓ 200 unprocessed rows in staging
STEP 3: Running transformations (staging → warehouse)...
  ✓ Warehouse updated successfully
============================================================
  PIPELINE COMPLETE in 3.4 seconds
  Rows extracted  : 200
  Rows to staging : 200
============================================================
```

### 6 · View the live dashboard

**No Power BI required.** Start the dashboard server, then open http://127.0.0.1:8050:

```bash
make dashboard
# or: python dashboard/server.py
```

In a second terminal, stream live orders (about 10 per minute, Ctrl+C to stop):

```bash
make live
# or: python scripts/live_simulator.py --rate 10
```

The header badge shows **LIVE** while the page reads MySQL. Without the server, the page can
still be served by any static server from the project root (e.g. `python -m http.server`) and
falls back to reading the CSV.

### 7 · Verify the data in MySQL

```sql
USE food_order_warehouse;
SELECT COUNT(*) FROM fact_orders;       -- 20,000 rows (+ any live orders)
SELECT COUNT(*) FROM dim_customers;     -- 20,000 unique customers
SELECT COUNT(*) FROM dim_restaurants;   -- 10 restaurants

USE food_order_staging;
SELECT * FROM etl_job_log ORDER BY job_id DESC LIMIT 5;   -- shows SUCCESS
```

---

## 🧪 Running Tests

```bash
make test
# or: python -m pytest tests/ -v
```

**20 tests** covering:
- CSV file structure & column presence
- Data quality (unique IDs, valid emails, positive amounts)
- Business rule validation (cancelled orders have no driver)
- Math integrity (total = qty × unit_price)
- Module-level extract function behaviour

---

## 📊 Dashboard Preview

The `dashboard/index.html` file provides a fully interactive analytics view:

| Metric | Chart Type |
|--------|-----------|
| Total Revenue · Orders · AOV · Delivery Rate | KPI Cards (animated) |
| Unique Customers · Avg Rating · Avg Delivery Time · Orders in Last 60 Min | KPI Cards + sparkline |
| Live Order Feed | Streaming list |
| Orders per Minute (last 30 min) | Live Bar Chart |
| Monthly Revenue Trend | Line Chart |
| Order Status Breakdown | Donut Chart (click to filter) |
| Daily Orders + 7-Day Average | Bar + Line |
| Delivery Time Distribution | Histogram |
| Revenue by Restaurant | Horizontal Bar (click to filter) |
| Revenue by Food Category | Bar Chart |
| Payment Method Split | Pie Chart |
| Orders by Weekday × Hour | Heatmap |
| Top 10 Food Items | Horizontal Bar |
| Avg Customer Rating | Bar Chart |
| Orders by City | Horizontal Bar (click to filter) |
| Top 10 Customers by Spend | Table |
| Recent Orders | Table (new rows highlighted) |

Filters for date range, restaurant, city and status apply to every visual.

---

## 🗄 Database Design

### Staging Layer (`food_order_staging`)

| Table | Purpose |
|-------|---------|
| `stg_orders` | Raw order data exactly as received; `is_processed` flag tracks what's been loaded |
| `etl_job_log` | Audit log — records every pipeline run with status, timing, and error messages |

### Warehouse Layer (`food_order_warehouse`) — Star Schema

| Table | Type | Key Column |
|-------|------|-----------|
| `fact_orders` | Fact | `source_order_id` (surrogate key joins) |
| `dim_customers` | Dimension | `customer_key` |
| `dim_restaurants` | Dimension | `restaurant_key` |
| `dim_food_items` | Dimension | `food_item_key` |
| `dim_date` | Dimension | `date_key` (YYYYMMDD integer) |

### Stored Procedures

| Procedure | What It Does |
|-----------|-------------|
| `sp_load_dim_customers` | Upserts customers (INSERT … ON DUPLICATE KEY UPDATE) |
| `sp_load_dim_restaurants` | Upserts restaurants |
| `sp_load_dim_food_items` | Upserts menu items |
| `sp_load_fact_orders` | Joins staging → dims, inserts to fact table |
| `sp_mark_staging_processed` | Marks staging rows as `is_processed = 1` |
| `sp_run_full_etl` | **Master procedure** — calls all above in a transaction |

---

## 🛠 Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| Data Storage | MySQL 8.0 | Industry-standard relational database |
| Transformation | MySQL Stored Procedures | Business logic lives in DB, not scattered in scripts |
| Orchestration | Python 3 | Cross-platform ETL runner with logging |
| Schema Design | Star Schema | Optimised for analytical queries |
| BI Reporting | Power BI Desktop | Industry-standard BI tool |
| Web Dashboard | HTML + Chart.js + Python API | Zero-install, live-updating analytics |
| Testing | pytest | 20 data quality & unit tests |
| CI/CD | GitHub Actions | Automated test runs on every push |

---

## 🔑 Key Concepts

| Concept | Explanation |
|---------|------------|
| **ETL** | Extract, Transform, Load — the 3-step data pipeline pattern |
| **Staging DB** | Raw data as received; never modified after loading |
| **Warehouse DB** | Cleaned, modelled, analytics-ready data |
| **Star Schema** | One central fact table surrounded by descriptive dimension tables |
| **Upsert** | Insert if new, update if already exists — avoids duplicates |
| **Idempotent** | Running the pipeline multiple times produces the same result |
| **Surrogate Key** | Auto-generated integer PK used in the warehouse (vs. natural business keys) |
| **ETL Job Log** | Audit trail — who ran what, when, and whether it succeeded |

---

## 🔄 Adding New Data

1. Add rows to `data/raw/food_orders_raw.csv`
   — or run `python scripts/generate_data.py --rows 500` to generate more
2. Run `python etl/pipeline.py` (or `make run`)
3. The pipeline is **idempotent** — only new rows are loaded, no duplicates
4. Refresh Power BI / reload `dashboard/index.html` to see updated charts

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

<div align="center">

**Maintained by [Mohammad](https://github.com/Mohammad233601)** · live dashboard, live order stream and DirectQuery setup

*Based on [food-order-etl-pipeline](https://github.com/anupkatuwal/food-order-etl-pipeline) by Anup Katuwal (MIT License)*

</div>
