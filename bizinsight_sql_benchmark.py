"""
BIZINSIGHT SQL benchmark runner (v2: filters, time grouping, joins, ratios).
Run from the project root after registering the full sales, inventory and orders CSVs.
Uses your existing .env; never paste API keys into this script.

Same pipeline calls and same EX / NF definitions as the first benchmark script.
Additions: difficulty column, a column-name-agnostic EX (exact_match_values) reported
next to the strict EX, per-difficulty / per-domain breakdown, p95 latency, and the
detail CSV is saved after every case so a crash does not lose results.
"""
import json, re, time
from pathlib import Path
import pandas as pd
from agents.sql_agent import run_sql_agent
from tools.sql_tools import run_sql

# (case_id, domain, difficulty, question, reference_sql)
CASES = [
# ---------- filters (easy) ----------
("F01","sales","easy","What is the total number of units sold in the Southeast region?","SELECT SUM(units_sold) AS total_units FROM sales WHERE region = 'Southeast'"),
("F02","sales","easy","What is the total revenue recorded in 2018?","SELECT SUM(revenue) AS total_revenue FROM sales WHERE CAST(date AS VARCHAR) LIKE '2018%'"),
("F03","sales","easy","What is the total revenue of the Health Beauty category?","SELECT SUM(revenue) AS total_revenue FROM sales WHERE category = 'Health Beauty'"),
("F04","sales","easy","How many sales records have more than one unit sold?","SELECT COUNT(*) AS row_count FROM sales WHERE units_sold > 1"),
("F05","sales","easy","What is the average unit price of the Watches Gifts category in the sales table?","SELECT AVG(unit_price) AS average_unit_price FROM sales WHERE category = 'Watches Gifts'"),
("F06","sales","easy","How many sales records are from the North region?","SELECT COUNT(*) AS row_count FROM sales WHERE region = 'North'"),
("F07","orders","easy","How many orders have the status Completed?","SELECT COUNT(*) AS order_count FROM orders WHERE status = 'Completed'"),
("F08","orders","easy","What is the total order value of Completed orders?","SELECT SUM(order_value) AS total_order_value FROM orders WHERE status = 'Completed'"),
("F09","orders","easy","What is the total order value of Cancelled orders?","SELECT SUM(order_value) AS total_order_value FROM orders WHERE status = 'Cancelled'"),
("F10","orders","easy","How many Pending orders are from the Southeast region?","SELECT COUNT(*) AS order_count FROM orders WHERE status = 'Pending' AND region = 'Southeast'"),
("F11","orders","easy","How many orders have a quantity greater than one?","SELECT COUNT(*) AS order_count FROM orders WHERE quantity > 1"),
("F12","inventory","easy","How many products are at or below their reorder level?","SELECT COUNT(*) AS product_count FROM inventory WHERE stock_quantity <= reorder_level"),
("F13","inventory","easy","How many products in the Southeast-WH warehouse are at or below their reorder level?","SELECT COUNT(*) AS product_count FROM inventory WHERE warehouse_location = 'Southeast-WH' AND stock_quantity <= reorder_level"),
("F14","inventory","easy","What is the average unit price of products in the Toys category in inventory?","SELECT AVG(unit_price) AS average_unit_price FROM inventory WHERE category = 'Toys'"),
("F15","inventory","easy","Which product has the highest unit price in inventory? Show its product id and price.","SELECT product_id, unit_price FROM inventory ORDER BY unit_price DESC, product_id LIMIT 1"),

# ---------- grouping, time, top-k, having (medium) ----------
("G01","sales","medium","Show total units sold for each month of 2018.","SELECT SUBSTR(CAST(date AS VARCHAR),1,7) AS month, SUM(units_sold) AS total_units FROM sales WHERE CAST(date AS VARCHAR) LIKE '2018%' GROUP BY SUBSTR(CAST(date AS VARCHAR),1,7) ORDER BY month"),
("G02","sales","medium","Show total revenue for each year.","SELECT SUBSTR(CAST(date AS VARCHAR),1,4) AS year, SUM(revenue) AS total_revenue FROM sales GROUP BY SUBSTR(CAST(date AS VARCHAR),1,4) ORDER BY year"),
("G03","orders","medium","How many orders were placed in each month of 2017?","SELECT SUBSTR(CAST(order_date AS VARCHAR),1,7) AS month, COUNT(*) AS order_count FROM orders WHERE CAST(order_date AS VARCHAR) LIKE '2017%' GROUP BY SUBSTR(CAST(order_date AS VARCHAR),1,7) ORDER BY month"),
("G04","orders","medium","What is the average order value in each region?","SELECT region, AVG(order_value) AS average_order_value FROM orders GROUP BY region ORDER BY region"),
("G05","orders","medium","Which five customers have the highest total order value?","SELECT customer_id, SUM(order_value) AS total_order_value FROM orders GROUP BY customer_id ORDER BY total_order_value DESC, customer_id LIMIT 5"),
("G06","sales","medium","Which three categories have the most distinct products sold?","SELECT category, COUNT(DISTINCT product_id) AS product_count FROM sales GROUP BY category ORDER BY product_count DESC, category LIMIT 3"),
("G07","sales","medium","What is the average unit price in each region of the sales table?","SELECT region, AVG(unit_price) AS average_unit_price FROM sales GROUP BY region ORDER BY region"),
("G08","orders","medium","Show the number of orders for each combination of region and status.","SELECT region, status, COUNT(*) AS order_count FROM orders GROUP BY region, status ORDER BY region, status"),
("G09","sales","medium","Which categories have total revenue above 1,000,000?","SELECT category, SUM(revenue) AS total_revenue FROM sales GROUP BY category HAVING SUM(revenue) > 1000000 ORDER BY total_revenue DESC, category"),
("G10","inventory","medium","How many products at or below reorder level are there in each warehouse location?","SELECT warehouse_location, COUNT(*) AS product_count FROM inventory WHERE stock_quantity <= reorder_level GROUP BY warehouse_location ORDER BY warehouse_location"),
("G11","sales","medium","Which five products have the highest total revenue?","SELECT product_id, SUM(revenue) AS total_revenue FROM sales GROUP BY product_id ORDER BY total_revenue DESC, product_id LIMIT 5"),
("G12","sales","medium","Which date had the highest total revenue, and what was the revenue?","SELECT CAST(date AS DATE) AS sales_date, SUM(revenue) AS total_revenue FROM sales GROUP BY CAST(date AS DATE) ORDER BY total_revenue DESC, sales_date LIMIT 1"),
("G13","inventory","medium","What is the total stock quantity in each category? Show the top five categories.","SELECT category, SUM(stock_quantity) AS total_stock FROM inventory GROUP BY category ORDER BY total_stock DESC, category LIMIT 5"),
("G14","orders","medium","Which regions have more than 5000 orders?","SELECT region, COUNT(*) AS order_count FROM orders GROUP BY region HAVING COUNT(*) > 5000 ORDER BY order_count DESC, region"),

# ---------- joins across tables (hard) ----------
("J01","orders","hard","Which five inventory categories have the highest total ordered quantity from Completed orders?","SELECT i.category, SUM(o.quantity) AS total_quantity FROM orders o JOIN inventory i ON o.product_id = i.product_id WHERE o.status = 'Completed' GROUP BY i.category ORDER BY total_quantity DESC, i.category LIMIT 5"),
("J02","orders","hard","What is the total order value by inventory category? Show the top five.","SELECT i.category, SUM(o.order_value) AS total_order_value FROM orders o JOIN inventory i ON o.product_id = i.product_id GROUP BY i.category ORDER BY total_order_value DESC, i.category LIMIT 5"),
("J03","orders","hard","How many distinct ordered products are at or below their reorder level?","SELECT COUNT(DISTINCT i.product_id) AS product_count FROM inventory i JOIN orders o ON o.product_id = i.product_id WHERE i.stock_quantity <= i.reorder_level"),
("J04","orders","hard","How many orders are for products in the Health Beauty inventory category?","SELECT COUNT(*) AS order_count FROM orders o JOIN inventory i ON o.product_id = i.product_id WHERE i.category = 'Health Beauty'"),
("J05","inventory","hard","What is the current stock quantity of the product with the highest total units sold?","SELECT i.product_id, i.stock_quantity FROM inventory i JOIN (SELECT product_id FROM sales GROUP BY product_id ORDER BY SUM(units_sold) DESC, product_id LIMIT 1) t ON i.product_id = t.product_id"),
("J06","inventory","hard","How many inventory products never appear in the sales table?","SELECT COUNT(*) AS unsold_products FROM inventory WHERE product_id NOT IN (SELECT DISTINCT product_id FROM sales)"),
("J07","orders","hard","Which warehouse location has the highest total ordered quantity?","SELECT i.warehouse_location, SUM(o.quantity) AS total_quantity FROM orders o JOIN inventory i ON o.product_id = i.product_id GROUP BY i.warehouse_location ORDER BY total_quantity DESC, i.warehouse_location LIMIT 1"),
("J08","orders","hard","How many customers placed orders in more than one region?","SELECT COUNT(*) AS customer_count FROM (SELECT customer_id FROM orders GROUP BY customer_id HAVING COUNT(DISTINCT region) > 1) t"),

# ---------- ratios and derived metrics (hard) ----------
("R01","orders","hard","What percentage of orders are Cancelled?","SELECT 100.0 * SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*) AS cancelled_percent FROM orders"),
("R02","orders","hard","What percentage of orders are Pending?","SELECT 100.0 * SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) / COUNT(*) AS pending_percent FROM orders"),
("R03","sales","hard","What is the average revenue per unit sold across all sales?","SELECT SUM(revenue) / SUM(units_sold) AS revenue_per_unit FROM sales"),
("R04","sales","hard","What percentage of total revenue comes from the Southeast region?","SELECT 100.0 * SUM(CASE WHEN region = 'Southeast' THEN revenue ELSE 0 END) / SUM(revenue) AS southeast_revenue_percent FROM sales"),
("R05","sales","hard","What is the average number of units sold per sales record?","SELECT AVG(units_sold) AS average_units FROM sales"),
("R06","inventory","hard","What percentage of inventory products are at or below their reorder level?","SELECT 100.0 * SUM(CASE WHEN stock_quantity <= reorder_level THEN 1 ELSE 0 END) / COUNT(*) AS below_reorder_percent FROM inventory"),
("R07","orders","hard","For each region, what percentage of orders are Cancelled?","SELECT region, 100.0 * SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*) AS cancelled_percent FROM orders GROUP BY region ORDER BY region"),
("R08","sales","hard","Which category has the highest revenue in each region?","SELECT region, category, total_revenue FROM (SELECT region, category, SUM(revenue) AS total_revenue, RANK() OVER (PARTITION BY region ORDER BY SUM(revenue) DESC) AS rnk FROM sales GROUP BY region, category) t WHERE rnk = 1 ORDER BY region, category"),
]

def norm(v):
    if pd.isna(v): return None
    if hasattr(v, "isoformat"): return v.isoformat()
    if hasattr(v, "item"): return norm(v.item())
    if isinstance(v, float): return round(v, 8)
    return v

def canonical(df):
    """Strict: column names and values (same as the first benchmark)."""
    if df is None or isinstance(df, str): return None
    f = df.copy()
    f.columns = [str(c).lower() for c in f.columns]
    rows = [tuple(norm(v) for v in row) for row in f.itertuples(index=False, name=None)]
    return tuple(f.columns), tuple(sorted(rows, key=repr))

def canonical_values(df):
    """Lenient: values only, ignores column aliases (rounded to 4 dp)."""
    if df is None or isinstance(df, str): return None
    def r(v):
        v = norm(v)
        return round(v, 4) if isinstance(v, float) else v
    rows = [tuple(r(v) for v in row) for row in df.itertuples(index=False, name=None)]
    return tuple(sorted(rows, key=repr))

def numeric_screen(answer, data):
    # Screening only: manual review remains necessary for dates, units and rounding.
    tokens = re.findall(r"(?<![A-Za-z])[-+]?\d[\d,]*(?:\.\d+)?%?", str(answer))
    if not tokens: return 1, ""
    values = set()
    if data is not None and not isinstance(data, str):
        for v in data.to_numpy().ravel():
            if pd.isna(v): continue
            try:
                x = float(v)
                values.update({str(int(x)) if x.is_integer() else str(x),
                               f"{x:.2f}", f"{x:,.0f}", f"{x:,.2f}"})
            except (TypeError, ValueError): pass
    flagged = []
    for t in tokens:
        try: x = float(t.replace(",", "").rstrip("%"))
        except ValueError: continue
        candidates = {str(int(x)) if x.is_integer() else str(x), f"{x:.2f}", f"{x:,.0f}", f"{x:,.2f}"}
        if not (candidates & values): flagged.append(t)
    return int(not flagged), ";".join(flagged)

def pct(s): return round(100 * s.mean(), 2)

def main():
    rows = []
    folder = Path("benchmark_results"); folder.mkdir(exist_ok=True)
    detail = folder / "bizinsight_sql_benchmark_v2_detail.csv"
    summary_file = folder / "bizinsight_sql_benchmark_v2_summary.json"
    for i, (cid, domain, difficulty, question, ref_sql) in enumerate(CASES, 1):
        print(f"[{i}/{len(CASES)}] {cid}: {question}", flush=True)
        start = time.perf_counter()
        try:
            out = run_sql_agent(question)
            latency = time.perf_counter() - start
            actual = out.get("data")
            if isinstance(actual, str): actual = None
            expected = run_sql(ref_sql)
            if isinstance(expected, str): raise RuntimeError(expected)
            ex = int(canonical(actual) == canonical(expected))
            ex_values = int(canonical_values(actual) == canonical_values(expected))
            nf, flagged = numeric_screen(out.get("answer", ""), actual)
            rows.append(dict(case_id=cid,domain=domain,difficulty=difficulty,question=question,
                status=out.get("status"),exact_match=ex,exact_match_values=ex_values,
                numeric_faithful_auto=nf,latency_seconds=round(latency,4),
                generated_sql=out.get("sql",""),reference_sql=ref_sql,answer=out.get("answer",""),
                generated_result=actual.to_json(orient="records",date_format="iso") if actual is not None else "",
                reference_result=expected.to_json(orient="records",date_format="iso"),
                numeric_tokens_flagged=flagged,error=""))
        except Exception as e:
            rows.append(dict(case_id=cid,domain=domain,difficulty=difficulty,question=question,
                status="error",exact_match=0,exact_match_values=0,numeric_faithful_auto=0,
                latency_seconds=round(time.perf_counter()-start,4),
                generated_sql="",reference_sql=ref_sql,answer="",generated_result="",reference_result="",
                numeric_tokens_flagged="",error=repr(e)))
        pd.DataFrame(rows).to_csv(detail,index=False)   # incremental save
    df = pd.DataFrame(rows)
    summary = {
        "question_count":len(df),
        "successful_runs":int((df.status=="success").sum()),
        "exact_matches_strict":int(df.exact_match.sum()),
        "execution_accuracy_percent_strict":pct(df.exact_match),
        "exact_matches_values_only":int(df.exact_match_values.sum()),
        "execution_accuracy_percent_values_only":pct(df.exact_match_values),
        "automated_numeric_faithfulness_screen_percent":pct(df.numeric_faithful_auto),
        "mean_latency_seconds":round(df.latency_seconds.mean(),4),
        "median_latency_seconds":round(df.latency_seconds.median(),4),
        "p95_latency_seconds":round(df.latency_seconds.quantile(0.95),4),
        "latency_std_seconds":round(df.latency_seconds.std(ddof=1),4),
        "ex_strict_by_difficulty":{k:pct(g.exact_match) for k,g in df.groupby("difficulty")},
        "ex_values_by_difficulty":{k:pct(g.exact_match_values) for k,g in df.groupby("difficulty")},
        "ex_strict_by_domain":{k:pct(g.exact_match) for k,g in df.groupby("domain")},
        "latency_definition":"End-to-end run_sql_agent time, including SQL-generation and answer-synthesis LLM calls.",
        "caution":"Automated NF is only a screening estimate. Manually review every answer and flagged token before reporting. Strict EX requires identical column names; values-only EX ignores aliases. Report which one the paper uses."
    }
    summary_file.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print("\nSUMMARY\n",json.dumps(summary,indent=2))
    print(f"\nSaved: {detail}\nSaved: {summary_file}")

if __name__ == "__main__":
    main()