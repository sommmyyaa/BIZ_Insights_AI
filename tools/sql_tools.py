from pathlib import Path
import duckdb
import pandas as pd

# Find the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Path to the DuckDB database
DATABASE_PATH = PROJECT_ROOT / "database" / "business_data.duckdb"

# Connect to DuckDB
DATABASE_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)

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

        # Find all tables currently available in DuckDB
        tables = con.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'main'
              AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """).fetchall()

        # Read the schema of each discovered table
        for (table_name,) in tables:
            schemas[table_name] = con.execute(
                f'DESCRIBE "{table_name}"'
            ).df()

        return schemas

    except Exception as e:
        return f"Schema Error: {e}"



def register_csv_tables(files):
    """
    Register multiple CSV files as DuckDB tables.
    Supports both file paths and Streamlit UploadedFile objects.
    """

    registered_tables = {}

    for table_name, uploaded_file in files.items():
        try:
            # Validate table name
            if (
                not table_name
                or not table_name.replace("_", "").isalnum()
            ):
                raise ValueError(
                    f"Invalid table name: {table_name}"
                )

            # Handle normal file paths
            if isinstance(uploaded_file, (str, Path)):

                csv_path = Path(uploaded_file).resolve()

                if not csv_path.is_file():
                    raise FileNotFoundError(
                        f"CSV file not found: {csv_path}"
                    )

                con.execute(
                    f"""
                    CREATE OR REPLACE TABLE "{table_name}" AS
                    SELECT * FROM read_csv_auto(?)
                    """,
                    [str(csv_path)],
                )

            # Handle Streamlit UploadedFile objects
            else:
                uploaded_file.seek(0)

                df = pd.read_csv(uploaded_file)

                if df.empty:
                    raise ValueError("CSV file is empty.")

                con.register("uploaded_dataframe", df)

                try:
                    con.execute(
                        f"""
                        CREATE OR REPLACE TABLE "{table_name}" AS
                        SELECT * FROM uploaded_dataframe
                        """
                    )
                finally:
                    con.unregister("uploaded_dataframe")

            # Count registered rows
            row_count = con.execute(
                f'SELECT COUNT(*) FROM "{table_name}"'
            ).fetchone()[0]

            registered_tables[table_name] = {
                "status": "success",
                "rows": row_count,
            }

        except Exception as e:
            registered_tables[table_name] = {
                "status": "error",
                "message": str(e),
            }

    return registered_tables
