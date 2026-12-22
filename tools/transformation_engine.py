
import pandas as pd


def transform_sales_data(df, mapping):
    """
    Rename uploaded sales columns into the standard schema.
    """

    try:
        if df is None or df.empty:
            raise ValueError("No data available for transformation.")

        if not mapping:
            raise ValueError("Column mapping is empty.")

        # Rename original columns to standard columns
        transformed_df = df.rename(columns=mapping).copy()

        # Convert date into standard datetime format
        if "date" in transformed_df.columns:
            transformed_df["date"] = pd.to_datetime(
                transformed_df["date"],
                errors="coerce"
            )

        # Convert numeric columns
        numeric_columns = [
            "units_sold",
            "unit_price",
            "revenue"
        ]

        for column in numeric_columns:
            if column in transformed_df.columns:
                transformed_df[column] = pd.to_numeric(
                    transformed_df[column],
                    errors="coerce"
                )

        # Calculate revenue if it is missing
        if (
            "revenue" not in transformed_df.columns
            and {"units_sold", "unit_price"}.issubset(transformed_df.columns)
        ):
            transformed_df["revenue"] = (
                transformed_df["units_sold"]
                * transformed_df["unit_price"]
            )

        return {
            "status": "success",
            "data": transformed_df,
            "message": "Sales data transformed successfully."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def transform_inventory_data(df, mapping):

    try:
        if df is None or df.empty:
            raise ValueError("Inventory dataset is empty.")

        if not mapping:
            raise ValueError("Column mapping is empty.")

        # Rename company columns to standard columns
        transformed_df = df.rename(columns=mapping).copy()

        # Convert numeric columns
        numeric_columns = [
            "unit_price",
            "stock_quantity",
            "reorder_level"
        ]

        for column in numeric_columns:

            if column in transformed_df.columns:

                transformed_df[column] = pd.to_numeric(
                    transformed_df[column],
                    errors="coerce"
                )

        return {
            "status": "success",
            "data": transformed_df,
            "message": "Inventory data transformed successfully."
        }

    except Exception as e:

        return {
            "status": "error",
            "message": str(e)
        }

def transform_orders_data(df, mapping):

    try:
        if df is None or df.empty:
            raise ValueError("Orders dataset is empty.")

        if not mapping:
            raise ValueError("Column mapping is empty.")

        # Rename company columns to standard columns
        transformed_df = df.rename(columns=mapping).copy()

        # Convert order date
        if "order_date" in transformed_df.columns:
            transformed_df["order_date"] = pd.to_datetime(
                transformed_df["order_date"],
                errors="coerce"
            )

        # Convert numeric columns
        numeric_columns = [
            "quantity",
            "order_value"
        ]

        for column in numeric_columns:

            if column in transformed_df.columns:
                transformed_df[column] = pd.to_numeric(
                    transformed_df[column],
                    errors="coerce"
                )

        return {
            "status": "success",
            "data": transformed_df,
            "message": "Orders data transformed successfully."
        }

    except Exception as e:

        return {
            "status": "error",
            "message": str(e)
        }
