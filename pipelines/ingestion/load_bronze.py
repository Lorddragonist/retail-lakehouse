"""
Bronze ingestion script.
Loads raw CSVs from data/raw/ into the bronze schema in Postgres.
Idempotent: safe to run multiple times (uses TRUNCATE + INSERT).
"""

import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# -------------------------------
# Config
# -------------------------------
load_dotenv()

DB_USER = os.getenv("POSTGRES_USER", "retail_user")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "retail_pass_2026")
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "retail_lakehouse")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "raw"

# Map CSV filenames to clean table names in bronze schema
TABLE_MAP = {
    "olist_customers_dataset.csv": "customers",
    "olist_geolocation_dataset.csv": "geolocation",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_orders_dataset.csv": "orders",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "product_category_name_translation.csv": "category_translation",
}


def load_csv_to_bronze(engine, csv_path: Path, table_name: str) -> int:
    """Load a single CSV into bronze schema. Returns row count."""
    
    df = pd.read_csv(csv_path)
    
    # Add integration metadata
    df["__ingested_at"] = datetime.now(timezone.utc)
    
    # Write to bronze schema (replace = DROP + CREATE)
    df.to_sql(
        name=table_name,
        con=engine,
        schema="bronze",
        if_exists="replace",
        index=False,
    )
    
    return len(df)

def main():
    print("=" * 60)
    print("BROZE INGESTION")
    print(f"Source: {DATA_DIR}")
    print(f"Target: {DATABASE_URL.replace(DB_PASS, '****')}")
    print("=" * 60)
    
    engine = create_engine(DATABASE_URL)
    
    # Verify connection
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print("Database connection OK\n")
    
    total_rows = 0
    
    for csv_file, table_name in TABLE_MAP.items():
        csv_path = DATA_DIR / csv_file
        
        if not csv_path.exists():
            print(f"  [SKIP]  {csv_file} (file not found)")
            continue
        
        row_count = load_csv_to_bronze(engine, csv_path, table_name)
        total_rows += row_count
        print(f"  [OK] bronze.{table_name:25s} <- {row_count:>7,} rows")
    
    print(f"\nDone. Total rows loaded: {total_rows:,}")
    engine.dispose()
    
if __name__ == "__main__":
    main()