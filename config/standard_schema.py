
SALES_SCHEMA = {
    "date": {
        "required": True,
        "aliases": [
            "date",
            "sale_date",
            "transaction_date",
            "order_date",
            "invoice_date"
        ]
    },

    "product_id": {
        "required": True,
        "aliases": [
            "product_id",
            "item_code",
            "sku",
            "product_code",
            "item_id"
        ]
    },

    "product_name": {
        "required": False,
        "aliases": [
            "product_name",
            "item_name",
            "product",
            "item"
        ]
    },

    "category": {
        "required": False,
        "aliases": [
            "category",
            "product_category",
            "item_category"
        ]
    },

    "region": {
        "required": False,
        "aliases": [
            "region",
            "zone",
            "location",
            "sales_region"
        ]
    },

    "units_sold": {
        "required": True,
        "aliases": [
            "units_sold",
            "quantity",
            "qty",
            "quantity_sold",
            "sold_quantity"
        ]
    },

    "unit_price": {
        "required": False,
        "aliases": [
            "unit_price",
            "selling_price",
            "price",
            "sale_price"
        ]
    },

    "revenue": {
        "required": False,
        "aliases": [
            "revenue",
            "sales",
            "total_sales",
            "sales_amount",
            "total_amount"
        ]
    }
}

INVENTORY_SCHEMA = {
    "product_id": {
        "required": True,
        "aliases": [
            "product_id",
            "item_id",
            "sku",
            "item_code",
            "product_code"
        ]
    },

    "product_name": {
        "required": True,
        "aliases": [
            "product_name",
            "item_name",
            "product",
            "item"
        ]
    },

    "category": {
        "required": False,
        "aliases": [
            "category",
            "product_category",
            "item_category"
        ]
    },

    "unit_price": {
        "required": False,
        "aliases": [
            "unit_price",
            "price",
            "selling_price",
            "cost_price"
        ]
    },

    "stock_quantity": {
        "required": True,
        "aliases": [
            "stock_quantity",
            "available_stock",
            "current_stock",
            "quantity_in_stock",
            "inventory_quantity",
            "stock"
        ]
    },

    "reorder_level": {
        "required": False,
        "aliases": [
            "reorder_level",
            "minimum_stock",
            "min_stock",
            "reorder_point"
        ]
    },

    "warehouse_location": {
        "required": False,
        "aliases": [
            "warehouse_location",
            "warehouse",
            "location",
            "storage_location"
        ]
    }
}

ORDERS_SCHEMA = {

    "order_id": {
        "required": True,
        "aliases": [
            "order_id",
            "order_number",
            "transaction_id",
            "invoice_id",
            "purchase_id"
        ]
    },

    "order_date": {
        "required": True,
        "aliases": [
            "order_date",
            "date",
            "transaction_date",
            "purchase_date",
            "booking_date"
        ]
    },

    "customer_id": {
        "required": False,
        "aliases": [
            "customer_id",
            "client_id",
            "buyer_id",
            "user_id"
        ]
    },

    "region": {
        "required": False,
        "aliases": [
            "region",
            "zone",
            "location",
            "sales_region",
            "area"
        ]
    },

    "product_id": {
        "required": True,
        "aliases": [
            "product_id",
            "item_id",
            "sku",
            "item_code",
            "product_code"
        ]
    },

    "quantity": {
        "required": True,
        "aliases": [
            "quantity",
            "qty",
            "order_quantity",
            "units",
            "purchased_quantity"
        ]
    },

    "status": {
        "required": False,
        "aliases": [
            "status",
            "order_status",
            "delivery_status",
            "payment_status"
        ]
    },

    "order_value": {
        "required": False,
        "aliases": [
            "order_value",
            "total_amount",
            "order_amount",
            "total_price",
            "sales_amount"
        ]
    }
}

