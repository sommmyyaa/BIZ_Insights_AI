
from tools.sql_tools import register_csv_tables, get_schema

files = {
    "sales": "data/sales.csv",
    "inventory": "data/inventory.csv",
    "orders": "data/orders.csv",
}

# Register all CSV files as DuckDB tables
results = register_csv_tables(files)

print("Registration Results:")

for table_name, result in results.items():
    print(f"\nTable: {table_name}")
    print("Status:", result["status"])

    if result["status"] == "success":
        print("Rows:", result["rows"])
    else:
        print("Error:", result["message"])

# Verify the tables exist and their schemas can be read
print("\nAvailable Table Schemas:")
schemas = get_schema()
print(schemas)
