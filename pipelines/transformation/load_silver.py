"""
Silver transformation script.
Reads from bronze schema, applies type casting and cleaning,
loads into silver schema with propper type and constraints.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

DB_USER = os.getenv("POSTGRES_USER", "retail_user")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "retail_pass_2026")
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "retail_lakehouse")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Order matters: parent tables first, then children (FK dependencies)
TRANSFORMS = [
    {
        "name": "customers",
        "sql": """
        INSERT INTO silver.customers
        SELECT DISTINCT
            customer_id,
            customer_unique_id,
            customer_zip_code_prefix,
            customer_city,
            customer_state,
            _ingested_at
        FROM bronze.customers
        WHERE customer_id IS NOT NULL
        """,
    },
    {
        "name": "sellers",
        "sql": """
        INSERT INTO silver.sellers
            SELECT DISTINCT
                seller_id,
                seller_zip_code_prefix,
                seller_city,
                seller_state,
                _ingested_at
            FROM bronze.sellers
            WHERE seller_id IS NOT NULL
        """,
    },
    {
        "name": "products",
        "sql": """
            INSERT INTO silver.products
            SELECT DISTINCT ON (product_id)
                product_id,
                product_category_name,
                product_name_lenght::INTEGER,
                product_description_lenght::INTEGER,
                product_photos_qty::INTEGER,
                product_weight_g::INTEGER,
                product_length_cm::INTEGER,
                product_height_cm::INTEGER,
                product_width_cm::INTEGER,
                _ingested_at
            FROM bronze.products
            WHERE product_id IS NOT NULL
            ORDER BY product_id, _ingested_at DESC
        """,
    },
    {
        "name": "orders",
        "sql": """
            INSERT INTO silver.orders
            SELECT DISTINCT ON (order_id)
                order_id,
                customer_id,
                order_status,
                order_purchase_timestamp::TIMESTAMP,
                NULLIF(order_approved_at, '')::TIMESTAMP,
                NULLIF(order_delivered_carrier_date, '')::TIMESTAMP,
                NULLIF(order_delivered_customer_date, '')::TIMESTAMP,
                NULLIF(order_estimated_delivery_date, '')::TIMESTAMP,
                _ingested_at
            FROM bronze.orders
            WHERE order_id IS NOT NULL
                AND customer_id IN (SELECT customer_id FROM silver.customers)
            ORDER BY order_id, _ingested_at DESC
        """,
    },
    {
        "name": "order_items",
        "sql": """
            INSERT INTO silver.order_items
            SELECT
                order_id,
                order_item_id::INTEGER,
                product_id,
                seller_id,
                shipping_limit_date::TIMESTAMP,
                price::NUMERIC(10,2),
                freight_value::NUMERIC(10,2),
                _ingested_at
            FROM bronze.order_items
            WHERE order_id IN (SELECT order_id FROM silver.orders)
                AND product_id IN (SELECT product_id FROM silver.products)
                AND seller_id IN (SELECT seller_id FROM silver.sellers)
        """,
    },
    {
        "name": "order_payments",
        "sql": """
            INSERT INTO silver.order_payments
            SELECT
                order_id,
                payment_sequential::INTEGER,
                payment_type,
                payment_installments::INTEGER,
                payment_value::NUMERIC(10,2),
                _ingested_at
            FROM bronze.order_payments
            WHERE order_id IN (SELECT order_id FROM silver.orders)
        """,
    },
    {
        "name": "order_reviews",
        "sql": """
            INSERT INTO silver.order_reviews
            SELECT DISTINCT ON (review_id, order_id)
                review_id,
                order_id,
                review_score::INTEGER,
                NULLIF(review_comment_title, ''),
                NULLIF(review_comment_message, ''),
                review_creation_date::TIMESTAMP,
                NULLIF(review_answer_timestamp, '')::TIMESTAMP,
                _ingested_at
            FROM bronze.order_reviews
            WHERE order_id IN (SELECT order_id FROM silver.orders)
                AND review_score IS NOT NULL
            ORDER BY review_id, order_id, _ingested_at DESC
        """,
    },
    {
        "name": "geolocation",
        "sql": """
            INSERT INTO silver.geolocation
            SELECT
                geolocation_zip_code_prefix,
                geolocation_lat::NUMERIC(10,6),
                geolocation_lng::NUMERIC(10,6),
                geolocation_city,
                geolocation_state,
                _ingested_at
            FROM bronze.geolocation
            WHERE geolocation_zip_code_prefix IS NOT NULL
        """,
    },
    {
        "name": "category_translation",
        "sql": """
            INSERT INTO silver.category_translation
            SELECT DISTINCT ON (product_category_name)
                product_category_name,
                product_category_name_english,
                _ingested_at
            FROM bronze.category_translation
            WHERE product_category_name IS NOT NULL
            ORDER BY product_category_name, _ingested_at DESC
        """,
    },
]

def main():
    print("=" * 60)
    print("SILVER TRANSFORMATION")
    print(f"Target: {DATABASE_URL.replace(DB_PASS, '***')}")
    print("=" * 60)
    
    engine = create_engine(DATABASE_URL)
    
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print("Database connection OK\n")
    
    total_rows = 0
    
    with engine.begin() as conn:
        for t in TRANSFORMS:
            # Truncate first (indempotent)
            conn.execute(text(f"TRUNCATE TABLE silver.{t['name']} CASCADE"))
            
            result = conn.execute(text(t["sql"]))
            row_count = result.rowcount
            total_rows += row_count
            print(f"  [OK] silver.{t['name']:25s} <- {row_count:>10,} rows")
            
    print(f"\nDone. Total rows loaded: {total_rows:,}")
    engine.dispose()
    
if __name__ == "__main__":
    main()