
import pandas as pd

from tools.file_loader import load_file
from tools.data_profiler import profile_data
from tools.schema_mapper import map_sales_columns, apply_manual_mapping
from tools.transformation_engine import transform_sales_data
from tools.schema_validator import validate_standard_sales
from tools.schema_mapper import map_inventory_columns
from tools.transformation_engine import transform_inventory_data
from tools.schema_validator import validate_standard_inventory
from tools.schema_mapper import map_orders_columns
from tools.transformation_engine import transform_orders_data
from tools.schema_validator import validate_standard_orders

from tools.sql_tools import con

from config.standard_schema import (
    SALES_SCHEMA,
    INVENTORY_SCHEMA,
    ORDERS_SCHEMA
)


def process_sales_file(uploaded_file, confirm_mapping=False, manual_mapping=None):
    """
    Complete sales data standardization pipeline.

    Steps:
    1. Load uploaded CSV/Excel file.
    2. Profile the uploaded data.
    3. Map company columns to standard sales schema.
    4. Wait for mapping confirmation.
    5. Transform the data.
    6. Validate standardized data.
    7. Register standardized data in DuckDB.
    """

    try:

        # -----------------------------------
        # STEP 1: Load File
        # -----------------------------------

        load_result = load_file(uploaded_file)

        if load_result["status"] != "success":
            return {
                "status": "error",
                "stage": "file_loading",
                "message": load_result["message"]
            }

        df = load_result["data"]

        # -----------------------------------
        # STEP 2: Profile Data
        # -----------------------------------

        profile_result = profile_data(df)

        if profile_result["status"] != "success":
            return {
                "status": "error",
                "stage": "profiling",
                "message": profile_result["message"]
            }

        # -----------------------------------
        # STEP 3: Map Columns
        # -----------------------------------

        mapping_result = map_sales_columns(
            df.columns.tolist()
        )

        # Apply manual mappings supplied by the user for unknown columns.
        if manual_mapping:
            mapping_result = apply_manual_mapping(
                df.columns.tolist(),
                mapping_result,
                manual_mapping,
                SALES_SCHEMA
            )

        mapping = mapping_result["mapping"]

        # Ask for manual mapping when required standard columns are still missing.
        if mapping_result["missing_required"]:
            return {
                "status": "manual_mapping_required",
                "stage": "schema_mapping",
                "message": "Some required sales columns need manual mapping.",
                "filename": load_result["filename"],
                "mapping": mapping,
                "missing_required": mapping_result["missing_required"],
                "unmatched_columns": mapping_result["unmatched_columns"],
                "profile": profile_result
            }

        # -----------------------------------
        # STEP 4: Mapping Confirmation
        # -----------------------------------

        if not confirm_mapping:
            return {
                "status": "mapping_confirmation_required",
                "message": "Please review and confirm the column mapping.",
                "filename": load_result["filename"],
                "mapping": mapping,
                "unmatched_columns": mapping_result["unmatched_columns"],
                "profile": profile_result
            }

        # -----------------------------------
        # STEP 5: Transform Data
        # -----------------------------------

        transformation_result = transform_sales_data(
            df,
            mapping
        )

        if transformation_result["status"] != "success":
            return {
                "status": "error",
                "stage": "transformation",
                "message": transformation_result["message"]
            }

        standardized_df = transformation_result["data"]

        # -----------------------------------
        # STEP 6: Validate Standardized Data
        # -----------------------------------

        validation_result = validate_standard_sales(
            standardized_df
        )

        if validation_result["status"] != "success":
            return {
                "status": "error",
                "stage": "schema_validation",
                "message": validation_result.get(
                    "message",
                    "Sales data validation failed."
                ),
                "errors": validation_result.get("errors", []),
                "invalid_rows": validation_result.get(
                    "invalid_rows", {}
                )
            }

        # -----------------------------------
        # STEP 7: Register in DuckDB
        # -----------------------------------

        con.register(
            "standardized_sales_dataframe",
            standardized_df
        )

        try:

            con.execute("""
                CREATE OR REPLACE TABLE sales AS
                SELECT *
                FROM standardized_sales_dataframe
            """)

        finally:

            con.unregister(
                "standardized_sales_dataframe"
            )

        # -----------------------------------
        # STEP 8: Return Final Results
        # -----------------------------------

        return {
            "status": "success",
            "message": "Sales data standardized and registered successfully.",
            "filename": load_result["filename"],
            "total_rows": len(standardized_df),
            "total_columns": len(standardized_df.columns),
            "mapping": mapping,
            "profile": profile_result,
            "validation": validation_result,
            "data": standardized_df
        }

    except Exception as e:

        return {
            "status": "error",
            "stage": "pipeline",
            "message": str(e)
        }

def process_inventory_file(uploaded_file, confirm_mapping=False, manual_mapping=None):

    try:

        # STEP 1: Load file
        load_result = load_file(uploaded_file)

        if load_result["status"] != "success":
            return {
                "status": "error",
                "stage": "file_loading",
                "message": load_result["message"]
            }

        df = load_result["data"]

        # STEP 2: Profile data
        profile_result = profile_data(df)

        if profile_result["status"] != "success":
            return {
                "status": "error",
                "stage": "profiling",
                "message": profile_result["message"]
            }

        # STEP 3: Map columns
        mapping_result = map_inventory_columns(
            df.columns.tolist()
        )

        # Apply manual mappings supplied by the user for unknown columns.
        if manual_mapping:
            mapping_result = apply_manual_mapping(
                df.columns.tolist(),
                mapping_result,
                manual_mapping,
                INVENTORY_SCHEMA
            )

        mapping = mapping_result["mapping"]

        # Ask for manual mapping when required standard columns are still missing.
        if mapping_result["missing_required"]:
            return {
                "status": "manual_mapping_required",
                "stage": "schema_mapping",
                "message": "Some required inventory columns need manual mapping.",
                "filename": load_result["filename"],
                "mapping": mapping,
                "missing_required": mapping_result["missing_required"],
                "unmatched_columns": mapping_result["unmatched_columns"],
                "profile": profile_result
            }

        # STEP 4: Ask for confirmation
        if not confirm_mapping:
            return {
                "status": "mapping_confirmation_required",
                "filename": load_result["filename"],
                "mapping": mapping,
                "unmatched_columns": mapping_result["unmatched_columns"],
                "profile": profile_result
            }

        # STEP 5: Transform data
        transformation_result = transform_inventory_data(
            df, mapping
        )

        if transformation_result["status"] != "success":
            return {
                "status": "error",
                "stage": "transformation",
                "message": transformation_result["message"]
            }

        standardized_df = transformation_result["data"]

        # STEP 6: Validate data
        validation_result = validate_standard_inventory(
            standardized_df
        )

        if validation_result["status"] != "success":
            return {
                "status": "error",
                "stage": "schema_validation",
                "message": validation_result.get("message"),
                "invalid_rows": validation_result.get("invalid_rows", {})
            }

        # STEP 7: Register in DuckDB
        con.register(
            "standardized_inventory_dataframe",
            standardized_df
        )

        try:
            con.execute("""
                CREATE OR REPLACE TABLE inventory AS
                SELECT *
                FROM standardized_inventory_dataframe
            """)
        finally:
            con.unregister(
                "standardized_inventory_dataframe"
            )

        return {
            "status": "success",
            "message": "Inventory data standardized and registered successfully.",
            "filename": load_result["filename"],
            "total_rows": len(standardized_df),
            "total_columns": len(standardized_df.columns),
            "mapping": mapping,
            "profile": profile_result,
            "validation": validation_result,
            "data": standardized_df
        }

    except Exception as e:
        return {
            "status": "error",
            "stage": "pipeline",
            "message": str(e)
        }

def process_orders_file(uploaded_file, confirm_mapping=False, manual_mapping=None):

    try:

        # STEP 1: Load file
        load_result = load_file(uploaded_file)

        if load_result["status"] != "success":
            return {
                "status": "error",
                "stage": "file_loading",
                "message": load_result["message"]
            }

        df = load_result["data"]

        # STEP 2: Profile data
        profile_result = profile_data(df)

        if profile_result["status"] != "success":
            return {
                "status": "error",
                "stage": "profiling",
                "message": profile_result["message"]
            }

        # STEP 3: Map columns
        mapping_result = map_orders_columns(
            df.columns.tolist()
        )

        # Apply manual mappings supplied by the user for unknown columns.
        if manual_mapping:
            mapping_result = apply_manual_mapping(
                df.columns.tolist(),
                mapping_result,
                manual_mapping,
                ORDERS_SCHEMA
            )

        mapping = mapping_result["mapping"]

        # Ask for manual mapping when required standard columns are still missing.
        if mapping_result["missing_required"]:
            return {
                "status": "manual_mapping_required",
                "stage": "schema_mapping",
                "message": "Some required orders columns need manual mapping.",
                "filename": load_result["filename"],
                "mapping": mapping,
                "missing_required": mapping_result["missing_required"],
                "unmatched_columns": mapping_result["unmatched_columns"],
                "profile": profile_result
            }

        # STEP 4: Mapping confirmation
        if not confirm_mapping:
            return {
                "status": "mapping_confirmation_required",
                "filename": load_result["filename"],
                "mapping": mapping,
                "unmatched_columns": mapping_result["unmatched_columns"],
                "profile": profile_result
            }

        # STEP 5: Transform data
        transformation_result = transform_orders_data(
            df, mapping
        )

        if transformation_result["status"] != "success":
            return {
                "status": "error",
                "stage": "transformation",
                "message": transformation_result["message"]
            }

        standardized_df = transformation_result["data"]

        # STEP 6: Validate data
        validation_result = validate_standard_orders(
            standardized_df
        )

        if validation_result["status"] != "success":
            return {
                "status": "error",
                "stage": "schema_validation",
                "message": validation_result.get("message"),
                "invalid_rows": validation_result.get("invalid_rows", {})
            }

        # STEP 7: Register in DuckDB
        con.register(
            "standardized_orders_dataframe",
            standardized_df
        )

        try:
            con.execute("""
                CREATE OR REPLACE TABLE orders AS
                SELECT *
                FROM standardized_orders_dataframe
            """)
        finally:
            con.unregister(
                "standardized_orders_dataframe"
            )

        return {
            "status": "success",
            "message": "Orders data standardized and registered successfully.",
            "filename": load_result["filename"],
            "total_rows": len(standardized_df),
            "total_columns": len(standardized_df.columns),
            "mapping": mapping,
            "profile": profile_result,
            "validation": validation_result,
            "data": standardized_df
        }

    except Exception as e:

        return {
            "status": "error",
            "stage": "pipeline",
            "message": str(e)
        }
