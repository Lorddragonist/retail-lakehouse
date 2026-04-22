-- ============================================================
-- SILVER SCHEMA — Typed, cleaned tables
-- ============================================================
-- Drop in reverse dependency order to avoid FK conflicts
DROP TABLE IF EXISTS silver.order_reviews CASCADE;
DROP TABLE IF EXISTS silver.order_payments CASCADE;
DROP TABLE IF EXISTS silver.order_items CASCADE;
DROP TABLE IF EXISTS silver.orders CASCADE;
DROP TABLE IF EXISTS silver.products CASCADE;
DROP TABLE IF EXISTS silver.sellers CASCADE;
DROP TABLE IF EXISTS silver.customers CASCADE;
DROP TABLE IF EXISTS silver.geolocation CASCADE;
DROP TABLE IF EXISTS silver.category_translation CASCADE;

-- -----------------------------------------------------------
-- 1. customers
-- -----------------------------------------------------------
CREATE TABLE silver.customers (
        customer_id         VARCHAR(32)     PRIMARY KEY,
        customer_unique_id  VARCHAR(32)     NOT NULL,
        customer_zip_code   VARCHAR(5)      NOT NULL,
        customer_city       VARCHAR(50)     NOT NULL,
        customer_state      CHAR(2)         NOT NULL,
        _ingested_at        TIMESTAMPTZ     NOT NULL
);

-- -----------------------------------------------------------
-- 2. sellers
-- -----------------------------------------------------------
CREATE TABLE silver.sellers (
        seller_id          VARCHAR(32)     PRIMARY KEY,
        seller_zip_code    VARCHAR(5)      NOT NULL,
        seller_city        VARCHAR(50)     NOT NULL,
        seller_state       CHAR(2)         NOT NULL,
        _ingested_at       TIMESTAMPTZ     NOT NULL
);

-- -----------------------------------------------------------
-- 3. products
-- -----------------------------------------------------------
CREATE TABLE silver.products (
        product_id                  VARCHAR(32)     PRIMARY KEY,
        product_category_name       VARCHAR(50),
        product_name_length         INTEGER,
        product_description_length  INTEGER,
        product_photos_qty          INTEGER,
        product_weight_g            INTEGER,
        product_length_cm           INTEGER,
        product_height_cm           INTEGER,
        product_width_cm            INTEGER,
        _ingested_at                TIMESTAMPTZ     NOT NULL
);

-- -----------------------------------------------------------
-- 4. orders (central table)
-- -----------------------------------------------------------
CREATE TABLE silver.orders (
        order_id                        VARCHAR(32)     PRIMARY KEY,
        customer_id                     VARCHAR(32)     NOT NULL REFERENCES silver.customers(customer_id),
        order_status                    VARCHAR(20)     NOT NULL,
        order_purchase_timestamp        TIMESTAMP       NOT NULL,
        order_approved_at               TIMESTAMP,
        order_delivered_carrier_date    TIMESTAMP,
        order_delivered_customer_date   TIMESTAMP,
        order_estimated_delivery_date   TIMESTAMP,
        _ingested_at                    TIMESTAMPTZ     NOT NULL
);

-- -----------------------------------------------------------
-- 5. order_items
-- -----------------------------------------------------------
CREATE TABLE silver.order_items (
        order_id                VARCHAR(32)     NOT NULL REFERENCES silver.orders(order_id),
        order_item_id           INTEGER         NOT NULL,
        product_id              VARCHAR(32)     NOT NULL REFERENCES silver.products(product_id),
        seller_id               VARCHAR(32)     NOT NULL REFERENCES silver.sellers(seller_id),
        shipping_limit_date     TIMESTAMP       NOT NULL,
        price                   NUMERIC(10,2)   NOT NULL,
        freight_value           NUMERIC(10,2)   NOT NULL,
        _ingested_at            TIMESTAMPTZ     NOT NULL,
        PRIMARY KEY (order_id, order_item_id)
);

-- -----------------------------------------------------------
-- 6. order_payments
-- -----------------------------------------------------------
CREATE TABLE silver.order_payments (
        order_id                VARCHAR(32)     NOT NULL REFERENCES silver.orders(order_id),
        payment_sequential      INTEGER         NOT NULL,
        payment_type            VARCHAR(20)     NOT NULL,
        payment_installments    INTEGER         NOT NULL,
        payment_value           NUMERIC(10,2)   NOT NULL,
        _ingested_at            TIMESTAMPTZ     NOT NULL,
        PRIMARY KEY (order_id, payment_sequential)
);

-- -----------------------------------------------------------
-- 7. order_reviews
-- -----------------------------------------------------------
CREATE TABLE silver.order_reviews (
    review_id                   VARCHAR(32) NOT NULL,
    order_id                    VARCHAR(32) NOT NULL REFERENCES silver.orders(order_id),
    review_score                INTEGER     NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title        TEXT,
    review_comment_message      TEXT,
    review_creation_date        TIMESTAMP   NOT NULL,
    review_answer_timestamp     TIMESTAMP,
    _ingested_at                TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (review_id, order_id)
);

-- -----------------------------------------------------------
-- 8. geolocation (no PK — has duplicates by design)
-- -----------------------------------------------------------
CREATE TABLE silver.geolocation (
    geolocation_zip_code    VARCHAR(5)      NOT NULL,
    geolocation_lat         NUMERIC(10,6)   NOT NULL,
    geolocation_lng         NUMERIC(10,6)   NOT NULL,
    geolocation_city        VARCHAR(50)     NOT NULL,
    geolocation_state       CHAR(2)         NOT NULL,
    _ingested_at            TIMESTAMPTZ     NOT NULL
);

-- -----------------------------------------------------------
-- 9. category_translation
-- -----------------------------------------------------------
CREATE TABLE silver.category_translation (
    product_category_name           VARCHAR(50) PRIMARY KEY,
    product_category_name_english   VARCHAR(50) NOT NULL,
    _ingested_at                    TIMESTAMPTZ NOT NULL
);