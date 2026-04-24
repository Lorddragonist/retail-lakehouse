"""
Data quality tests for the silver layer.
Run with: uv run pytest tests/ -v
"""

import os

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

DB_USER = os.getenv("POSTGRES_USER", "retail_user")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "retail_pass_2026")
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5433")
DB_NAME = os.getenv("POSTGRES_DB", "retail_lakehouse")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


@pytest.fixture(scope="module")
def conn():
    """Shared database connection for all tests."""
    engine = create_engine(DATABASE_URL)
    with engine.connect() as connection:
        yield connection
    engine.dispose()


# ----- Test 1: All silver tables exist -----
SILVER_TABLES = [
    "customers", "sellers", "products", "orders",
    "order_items", "order_payments", "order_reviews",
    "geolocation", "category_translation",
]


@pytest.mark.parametrize("table", SILVER_TABLES)
def test_table_exists_and_has_rows(conn, table):
    """Each silver table must exist and contain at least 1 row."""
    result = conn.execute(text(f"SELECT count(*) FROM silver.{table}"))
    count = result.scalar()
    assert count > 0, f"silver.{table} is empty"


# ----- Test 2: No duplicate PKs -----
PK_CHECKS = [
    ("customers", "customer_id"),
    ("sellers", "seller_id"),
    ("products", "product_id"),
    ("orders", "order_id"),
]


@pytest.mark.parametrize("table,pk", PK_CHECKS)
def test_no_duplicate_pks(conn, table, pk):
    """Primary keys must be unique — no duplicates allowed."""
    result = conn.execute(text(f"""
        SELECT {pk}, count(*) as cnt
        FROM silver.{table}
        GROUP BY {pk}
        HAVING count(*) > 1
        LIMIT 5
    """))
    dupes = result.fetchall()
    assert len(dupes) == 0, f"Duplicate PKs in silver.{table}: {dupes}"


# ----- Test 3: No null PKs -----
@pytest.mark.parametrize("table,pk", PK_CHECKS)
def test_no_null_pks(conn, table, pk):
    """Primary keys must never be NULL."""
    result = conn.execute(text(f"""
        SELECT count(*) FROM silver.{table} WHERE {pk} IS NULL
    """))
    null_count = result.scalar()
    assert null_count == 0, f"NULL PKs in silver.{table}: {null_count}"


# ----- Test 4: FK integrity -----
def test_orders_customer_fk(conn):
    """Every order must reference a valid customer."""
    result = conn.execute(text("""
        SELECT count(*)
        FROM silver.orders o
        LEFT JOIN silver.customers c ON o.customer_id = c.customer_id
        WHERE c.customer_id IS NULL
    """))
    orphans = result.scalar()
    assert orphans == 0, f"Orders with invalid customer_id: {orphans}"


def test_order_items_order_fk(conn):
    """Every order_item must reference a valid order."""
    result = conn.execute(text("""
        SELECT count(*)
        FROM silver.order_items oi
        LEFT JOIN silver.orders o ON oi.order_id = o.order_id
        WHERE o.order_id IS NULL
    """))
    orphans = result.scalar()
    assert orphans == 0, f"Order items with invalid order_id: {orphans}"


# ----- Test 5: Business rules -----
def test_review_scores_in_range(conn):
    """Review scores must be between 1 and 5."""
    result = conn.execute(text("""
        SELECT count(*)
        FROM silver.order_reviews
        WHERE review_score < 1 OR review_score > 5
    """))
    bad_scores = result.scalar()
    assert bad_scores == 0, f"Reviews with score outside 1-5: {bad_scores}"


def test_prices_are_positive(conn):
    """Prices and freight must be >= 0."""
    result = conn.execute(text("""
        SELECT count(*)
        FROM silver.order_items
        WHERE price < 0 OR freight_value < 0
    """))
    negatives = result.scalar()
    assert negatives == 0, f"Items with negative price/freight: {negatives}"


def test_orders_have_valid_dates(conn):
    """Purchase date must not be in the future (relative to dataset)."""
    result = conn.execute(text("""
        SELECT count(*)
        FROM silver.orders
        WHERE order_purchase_timestamp > '2025-01-01'
    """))
    future_orders = result.scalar()
    assert future_orders == 0, f"Orders with future dates: {future_orders}"