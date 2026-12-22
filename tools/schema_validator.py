
import pandas as pd
from config.standard_schema import INVENTORY_SCHEMA
from config.standard_schema import ORDERS_SCHEMA
from config.standard_schema import SALES_SCHEMA


def validate_standard_sales(df):
    """
    Validate transformed sales data before DuckDB registration.
    """

    if df is None or df.empty:
        return {
            "status": "error",
            "message": "Sales dataset is empty."
        }

    errors = []
    invalid_rows = {}

    # 1. Check required columns
    for column, details in SALES_SCHEMA.items():
        if details["required"] and column not in df.columns:
            errors.append(f"Missing required column: {column}")

    if errors:
        return {
            "status": "error",
            "errors": errors
        }

    # 2. Check missing values in required columns
    required_columns = [
        column
        for column, details in SALES_SCHEMA.items()
        if details["required"]
    ]

    for column in required_columns:
        count = int(df[column].isna().sum())

        if count > 0:
            invalid_rows[column] = count

    # 3. Check invalid dates
    invalid_dates = int(df["date"].isna().sum())

    if invalid_dates > 0:
        invalid_rows["invalid_dates"] = invalid_dates

    # 4. Check negative quantities
    negative_qty = int((df["units_sold"] < 0).sum())

    if negative_qty > 0:
        invalid_rows["negative_quantity"] = negative_qty

    # 5. Check negative prices
    if "unit_price" in df.columns:
        negative_price = int((df["unit_price"] < 0).sum())

        if negative_price > 0:
            invalid_rows["negative_unit_price"] = negative_price

    # 6. Check negative revenue
    if "revenue" in df.columns:
        negative_revenue = int((df["revenue"] < 0).sum())

        if negative_revenue > 0:
            invalid_rows["negative_revenue"] = negative_revenue

    # 7. Final result
    if invalid_rows:
        return {
            "status": "error",
            "message": "Invalid sales data found.",
            "invalid_rows": invalid_rows,
            "total_rows": len(df)
        }

    return {
        "status": "success",
        "message": "Sales data validation passed.",
        "total_rows": len(df),
        "invalid_rows": {}
    }


def validate_standard_inventory(df):

    if df is None or df.empty:
        return {
            "status": "error",
            "message": "Inventory dataset is empty."
        }

    errors = []
    invalid_rows = {}

    # 1. Check required columns
    for column, details in INVENTORY_SCHEMA.items():

        if details["required"] and column not in df.columns:
            errors.append(
                f"Missing required column: {column}"
            )

    if errors:
        return {
            "status": "error",
            "errors": errors
        }

    # 2. Check missing values in required columns
    required_columns = [
        column
        for column, details in INVENTORY_SCHEMA.items()
        if details["required"]
    ]

    for column in required_columns:

        missing_count = int(df[column].isna().sum())

        if missing_count > 0:
            invalid_rows[column] = missing_count

    # 3. Check blank product IDs and names
    for column in ["product_id", "product_name"]:

        blank_count = int(
            df[column].astype("string").str.strip().eq("").sum()
        )

        if blank_count > 0:
            invalid_rows[f"blank_{column}"] = blank_count

    # 4. Check numeric columns
    numeric_columns = [
        "stock_quantity",
        "unit_price",
        "reorder_level"
    ]

    for column in numeric_columns:

        if column in df.columns:

            invalid_count = int(df[column].isna().sum())

            if invalid_count > 0:
                invalid_rows[f"invalid_or_missing_{column}"] = invalid_count

    # 5. Return validation result
    if invalid_rows:

        return {
            "status": "error",
            "message": "Invalid inventory data found.",
            "invalid_rows": invalid_rows,
            "total_rows": len(df)
        }

    return {
        "status": "success",
        "message": "Inventory data validation passed.",
        "total_rows": len(df),
        "invalid_rows": {}
    }

def validate_standard_orders(df):

    if df is None or df.empty:
        return {
            "status": "error",
            "message": "Orders dataset is empty."
        }

    errors = []
    invalid_rows = {}

    # 1. Check required columns
    for column, details in ORDERS_SCHEMA.items():

        if details["required"] and column not in df.columns:
            errors.append(f"Missing required column: {column}")

    if errors:
        return {
            "status": "error",
            "errors": errors
        }

    # 2. Check missing required values
    required_columns = [
        column for column, details in ORDERS_SCHEMA.items()
        if details["required"]
    ]

    for column in required_columns:

        missing_count = int(df[column].isna().sum())

        if missing_count > 0:
            invalid_rows[column] = missing_count

    # 3. Check blank IDs
    for column in ["order_id", "product_id"]:

        blank_count = int(
            df[column].astype("string").str.strip().eq("").sum()
        )

        if blank_count > 0:
            invalid_rows[f"blank_{column}"] = blank_count

    # 4. Check invalid dates
    invalid_dates = int(df["order_date"].isna().sum())

    if invalid_dates > 0:
        invalid_rows["invalid_order_dates"] = invalid_dates

    # 5. Check numeric values
    numeric_columns = ["quantity", "order_value"]

    for column in numeric_columns:

        if column in df.columns:

            invalid_count = int(df[column].isna().sum())

            if invalid_count > 0:
                invalid_rows[f"invalid_or_missing_{column}"] = invalid_count

    # 6. Return result
    if invalid_rows:
        return {
            "status": "error",
            "message": "Invalid orders data found.",
            "invalid_rows": invalid_rows,
            "total_rows": len(df)
        }

    return {
        "status": "success",
        "message": "Orders data validation passed.",
        "total_rows": len(df),
        "invalid_rows": {}
    }
