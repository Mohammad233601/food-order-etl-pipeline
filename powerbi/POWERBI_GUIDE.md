# Power BI Dashboard Setup Guide

## Prerequisites
- Power BI Desktop installed (free download: https://powerbi.microsoft.com/desktop)
- MySQL Connector/NET installed (download from https://dev.mysql.com/downloads/connector/net/)
- ETL pipeline has been run at least once (warehouse has data)

---

## Step 1 — Install MySQL Connector for Power BI

Power BI needs a driver to talk to MySQL.

1. Go to https://dev.mysql.com/downloads/connector/net/
2. Download **MySQL Connector/NET** (the Windows installer)
3. Run the installer with default settings
4. Restart Power BI Desktop after installation

---

## Step 2 — Connect Power BI to MySQL

1. Open **Power BI Desktop**
2. Click **Home → Get Data → More...**
3. In the search box type `MySQL` and select **MySQL database**
4. Click **Connect**
5. Enter:
   - **Server**: `localhost`
   - **Database**: `food_order_warehouse`
6. Click **OK**
7. When prompted for credentials:
   - Select **Database** authentication
   - Enter your MySQL username (e.g. `root`) and password
8. Click **Connect**

---

## Step 3 — Load the Tables

The Navigator window will show all tables in `food_order_warehouse`.

Check the box next to each of these tables:
- ✅ `dim_customers`
- ✅ `dim_restaurants`
- ✅ `dim_food_items`
- ✅ `dim_date`
- ✅ `fact_orders`

Click **Load** (not Transform, unless you want to make changes first).

---

## Step 4 — Set Up Relationships (Star Schema)

Power BI may auto-detect relationships. Verify them manually:

1. Click the **Model** view icon (left sidebar, looks like a network)
2. You should see the tables. Draw or verify these relationships:
   - `fact_orders[customer_key]` → `dim_customers[customer_key]`
   - `fact_orders[restaurant_key]` → `dim_restaurants[restaurant_key]`
   - `fact_orders[food_item_key]` → `dim_food_items[food_item_key]`
   - `fact_orders[order_date_key]` → `dim_date[date_key]`

3. For each relationship, ensure:
   - Cardinality: **Many to one (*:1)**
   - Cross filter direction: **Single**

---

## Step 5 — Build Your Dashboard

### Suggested Visuals

**1. Total Revenue KPI Card**
- Visual: Card
- Field: `fact_orders[total_amount]` → Aggregation: Sum
- Title: "Total Revenue"

**2. Revenue by Restaurant (Bar Chart)**
- Visual: Clustered Bar Chart
- X-Axis: `dim_restaurants[restaurant_name]`
- Y-Axis: `fact_orders[total_amount]` (Sum)
- Title: "Revenue by Restaurant"

**3. Orders by Category (Donut Chart)**
- Visual: Donut Chart
- Legend: `dim_food_items[category]`
- Values: `fact_orders[order_key]` (Count)
- Title: "Orders by Food Category"

**4. Daily Revenue Trend (Line Chart)**
- Visual: Line Chart
- X-Axis: `dim_date[full_date]`
- Y-Axis: `fact_orders[total_amount]` (Sum)
- Title: "Daily Revenue Trend"

**5. Order Status Breakdown (Pie Chart)**
- Visual: Pie Chart
- Legend: `fact_orders[order_status]`
- Values: `fact_orders[order_key]` (Count)

**6. Top Customers Table**
- Visual: Table
- Columns: `dim_customers[customer_name]`, Count of orders, Sum of `total_amount`
- Sort by total_amount descending

---

## Step 6 — Add a Slicer (Filter)

Slicers let users interactively filter the dashboard.

1. Add a **Slicer** visual
2. Field: `dim_date[month_name]`
3. Now clicking a month filters all visuals on the page

Add another slicer:
- Field: `dim_restaurants[restaurant_city]`

---

## Step 7 — Refresh Data

When you run the ETL pipeline again with new data:

1. In Power BI Desktop: click **Home → Refresh**
2. All visuals will update with the latest warehouse data

To schedule automatic refresh (requires Power BI Service / Pro):
1. Publish your report to Power BI Service
2. Set up a scheduled refresh under dataset settings

---

## DAX Measures (Optional — Advanced)

DAX is Power BI's formula language. Add these measures for richer analytics:

```dax
-- Average Order Value
Avg Order Value = AVERAGE(fact_orders[total_amount])

-- Cancellation Rate
Cancellation Rate =
DIVIDE(
    COUNTROWS(FILTER(fact_orders, fact_orders[order_status] = "Cancelled")),
    COUNTROWS(fact_orders)
) * 100

-- Month-over-Month Revenue Change
MoM Revenue Change =
VAR CurrentMonth = SUM(fact_orders[total_amount])
VAR PrevMonth = CALCULATE(
    SUM(fact_orders[total_amount]),
    DATEADD(dim_date[full_date], -1, MONTH)
)
RETURN DIVIDE(CurrentMonth - PrevMonth, PrevMonth) * 100
```

To add a measure:
1. Right-click a table in the Fields pane → **New measure**
2. Type or paste the DAX formula
3. Press Enter

---

## Troubleshooting

| Problem | Solution |
|---|---|
| "MySQL database" not in Get Data list | Install MySQL Connector/NET and restart Power BI |
| Connection refused | Make sure MySQL server is running (`net start MySQL80` in CMD) |
| No data in visuals | Check that the ETL pipeline ran and warehouse has rows |
| Relationships missing | Go to Model view and manually draw the FK relationships |

---

## Live Dashboard (data that updates while you watch)

A normal **Import** model is a snapshot: visuals only change when you click **Refresh**.
For live visuals you need two things:

1. **Data that keeps changing.** `scripts/live_simulator.py` adds about 10 new orders per minute
   (one at a time, at random moments) and runs the ETL for each.
2. **Power BI querying MySQL directly (DirectQuery)** with **Automatic page refresh**
   turned on, so the visuals re-query on a timer.

### Step 1 — Start the live order stream

```bash
make live
# or: python scripts/live_simulator.py --rate 10   (about 10 orders per minute)
```

Leave it running (Ctrl+C stops it). Each batch prints a line like
`[tick 3] +4 orders ($120.45) → warehouse OK`. New orders are dated today, and the
simulator adds today's date to `dim_date` automatically.

### Step 2 — Connect in DirectQuery mode

The built-in **MySQL database** connector only supports **Import**. For DirectQuery, use
the **MariaDB** connector. MySQL and MariaDB speak the same protocol, and it works with
this MySQL 8 setup:

1. Install **MariaDB Connector/ODBC (64-bit)** from https://mariadb.com/downloads/connectors/
   (pick "ODBC connector"), then restart Power BI Desktop.
2. **Get Data → More… →** search `MariaDB` **→ Connect**.
3. Server: `127.0.0.1:3306`, Database: `food_order_warehouse`.
   **Data Connectivity mode: DirectQuery.**
4. Credentials: your MySQL user and password.
5. Load `fact_orders`, `dim_customers`, `dim_restaurants`, `dim_food_items`, `dim_date`
   and set up the same relationships as in Step 4 above.

> You can't switch an existing Import model to DirectQuery. Start a new report file for the live version.

### Step 3 — Turn on Automatic page refresh

1. Click an empty area of the report page (so no visual is selected).
2. **Format page** (paint roller) → **Page refresh** → **On**.
3. Refresh type **Auto page refresh**, interval e.g. **5 seconds**.

Power BI Desktop accepts intervals down to 1 second. Make the interval about the same as
the simulator's `--interval`.

### Step 4 — Live measures

Add these measures to `fact_orders`. `load_timestamp` is set when an order reaches the
warehouse, so it works as "arrival time":

```dax
Orders Today =
CALCULATE ( COUNTROWS ( fact_orders ),
    dim_date[full_date] = TODAY () )

Revenue Today =
CALCULATE ( SUM ( fact_orders[total_amount] ),
    dim_date[full_date] = TODAY () )

Orders Last 15 Min =
CALCULATE ( COUNTROWS ( fact_orders ),
    fact_orders[load_timestamp] >= NOW () - TIME ( 0, 15, 0 ) )

Last Order Received =
MAX ( fact_orders[load_timestamp] )
```

Suggested live page:
- **Cards:** Orders Today, Revenue Today, Orders Last 15 Min, Last Order Received
- **Line chart:** Axis `fact_orders[load_timestamp]` (date hierarchy turned off), Values = count of `order_key`
- **Bar chart:** Revenue Today by `dim_restaurants[restaurant_name]`
- **Donut:** Orders Today by `fact_orders[order_status]`

### Publishing to the Power BI Service

- The service can't reach `127.0.0.1` on your PC. Install the **On-premises data gateway**
  (standard mode) on the machine running MySQL, and map the data source to it.
- The service enforces a minimum page-refresh interval. In shared (Pro) workspaces it's
  much longer than in Desktop (30 minutes). Premium/Fabric capacities allow shorter intervals
  (set by the capacity admin). For second-by-second updates, present from **Power BI Desktop**.
- `NOW()`/`TODAY()` in the service use UTC, while `load_timestamp` uses MySQL server local time.
  Shift one of them if you're not in UTC.

### Live troubleshooting

| Problem | Solution |
|---|---|
| No "DirectQuery" option when connecting | You used the MySQL connector. Use **MariaDB** instead (Step 2) |
| MariaDB connector asks for components | Install the 64-bit MariaDB Connector/ODBC and restart Power BI |
| "Page refresh" not shown in Format pane | The model has Import tables. All tables must be DirectQuery |
| Visuals don't change | Check the simulator is printing `warehouse OK` lines, and that page refresh is **On** |
| Today's cards are blank | No orders today yet. Start the simulator |
