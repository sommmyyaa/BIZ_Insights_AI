from pathlib import Path
import duckdb

# Find the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Path to the DuckDB database
DATABASE_PATH = PROJECT_ROOT / "database" / "business_data.duckdb"

# Connect to DuckDB
con = duckdb.connect(str(DATABASE_PATH))


def run_sql(query):
    try:
        result = con.execute(query).df()
        return result
    except Exception as e:
        return f"SQL Error: {e}"


def get_schema():
    try:
        schemas = {}

        for table in ["sales", "orders", "inventory"]:
            schemas[table] = con.execute(f"DESCRIBE {table}").df()

        return schemas

    except Exception as e:
        return f"Schema Error: {e}"
