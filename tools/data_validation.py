
import pandas as pd


def validate_csv(file):
    """
    Read a CSV file and perform basic schema validation.
    """

    # Step 1: Read the uploaded CSV
    df = pd.read_csv(file)

    # Step 2: Check whether the file has data
    if df.empty:
        return {
            "status": "error",
            "message": "The uploaded CSV is empty.",
        }

    # Step 3: Check column names
    columns = df.columns.tolist()

    if not columns:
        return {
            "status": "error",
            "message": "No columns found in the CSV.",
        }

    # Step 4: Return basic information
    return {
        "status": "success",
        "rows": len(df),
        "columns": columns,
        "data_types": {
            column: str(dtype)
            for column, dtype in df.dtypes.items()
        },
        "message": "Basic validation passed.",
    }

def validate_multiple_csv(files):
    """Validate multiple CSV files together."""

    results = {}

    for filename, file in files.items():
        results[filename] = validate_csv(file)

    return results
