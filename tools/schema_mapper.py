
from config.standard_schema import SALES_SCHEMA
from config.standard_schema import ORDERS_SCHEMA

def normalize_name(name):
    """
    Normalize column names for matching.
    Example: Transaction Date -> transaction_date
    """
    return (
        str(name)
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
    )


def map_sales_columns(columns):
    """
    Match uploaded columns with standard sales columns
    using predefined aliases.
    """

    mapping = {}
    used_columns = set()
    unmatched_columns = []

    normalized_columns = {
        normalize_name(column): column
        for column in columns
    }

    for standard_column, details in SALES_SCHEMA.items():

        matched_column = None

        for alias in details["aliases"]:

            normalized_alias = normalize_name(alias)

            if normalized_alias in normalized_columns:

                original_column = normalized_columns[normalized_alias]

                if original_column not in used_columns:
                    matched_column = original_column
                    break

        if matched_column:
            mapping[matched_column] = standard_column
            used_columns.add(matched_column)

    # Identify uploaded columns that were not mapped
    for column in columns:
        if column not in used_columns:
            unmatched_columns.append(column)

    # Identify missing required standard columns
    missing_required = [
        column
        for column, details in SALES_SCHEMA.items()
        if details["required"] and column not in mapping.values()
    ]

    return {
        "status": "success" if not missing_required else "incomplete",
        "mapping": mapping,
        "missing_required": missing_required,
        "unmatched_columns": unmatched_columns
    }


from config.standard_schema import INVENTORY_SCHEMA


def map_inventory_columns(columns):

    mapping = {}
    used_columns = set()
    unmatched_columns = []

    # Normalize incoming column names
    normalized_columns = {
        normalize_name(column): column
        for column in columns
    }

    # Match company columns with standard schema
    for standard_column, details in INVENTORY_SCHEMA.items():

        matched_column = None

        for alias in details["aliases"]:

            normalized_alias = normalize_name(alias)

            if normalized_alias in normalized_columns:

                original_column = normalized_columns[normalized_alias]

                if original_column not in used_columns:
                    matched_column = original_column
                    break

        if matched_column:

            mapping[matched_column] = standard_column
            used_columns.add(matched_column)

    # Find unmatched columns
    for column in columns:

        if column not in used_columns:
            unmatched_columns.append(column)

    # Find missing required columns
    missing_required = [
        column
        for column, details in INVENTORY_SCHEMA.items()
        if details["required"] and column not in mapping.values()
    ]

    return {
        "status": "success" if not missing_required else "incomplete",
        "mapping": mapping,
        "missing_required": missing_required,
        "unmatched_columns": unmatched_columns
    }

def map_orders_columns(columns):

    mapping = {}
    used_columns = set()
    unmatched_columns = []

    # Normalize incoming column names
    normalized_columns = {
        normalize_name(column): column
        for column in columns
    }

    # Match company columns with standard schema
    for standard_column, details in ORDERS_SCHEMA.items():

        matched_column = None

        for alias in details["aliases"]:

            normalized_alias = normalize_name(alias)

            if normalized_alias in normalized_columns:

                original_column = normalized_columns[normalized_alias]

                if original_column not in used_columns:
                    matched_column = original_column
                    break

        if matched_column:
            mapping[matched_column] = standard_column
            used_columns.add(matched_column)

    # Find unmatched columns
    for column in columns:

        if column not in used_columns:
            unmatched_columns.append(column)

    # Find missing required columns
    missing_required = [
        column
        for column, details in ORDERS_SCHEMA.items()
        if details["required"] and column not in mapping.values()
    ]

    return {
        "status": "success" if not missing_required else "incomplete",
        "mapping": mapping,
        "missing_required": missing_required,
        "unmatched_columns": unmatched_columns
    }

def apply_manual_mapping(columns, mapping_result, manual_mapping, schema):
    """
    Apply user-provided mappings to columns that automatic
    mapping could not recognize.

    manual_mapping format:
    {
        "SKU_Code": "product_id",
        "Item_Title": "product_name"
    }
    """

    mapping = mapping_result["mapping"].copy()
    unmatched_columns = mapping_result["unmatched_columns"].copy()

    # Validate and apply manual mappings
    for source_column, standard_column in manual_mapping.items():

        # Source column must exist in uploaded data
        if source_column not in columns:
            raise ValueError(
                f"Source column '{source_column}' does not exist."
            )

        # Only allow columns not already mapped automatically
        if source_column not in unmatched_columns:
            raise ValueError(
                f"Column '{source_column}' is already mapped."
            )

        # Target must exist in the selected standard schema
        if standard_column not in schema:
            raise ValueError(
                f"Invalid standard column: '{standard_column}'."
            )

        # Do not allow two source columns to map to one target
        if standard_column in mapping.values():
            raise ValueError(
                f"Standard column '{standard_column}' is already mapped."
            )

        mapping[source_column] = standard_column
        unmatched_columns.remove(source_column)

    # Recalculate missing required columns
    missing_required = [
        column
        for column, details in schema.items()
        if details["required"] and column not in mapping.values()
    ]

    return {
        "status": "success" if not missing_required else "incomplete",
        "mapping": mapping,
        "missing_required": missing_required,
        "unmatched_columns": unmatched_columns
    }
