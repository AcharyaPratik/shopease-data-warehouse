-- ============================================================
-- ETL watermark (Week 5): tracks the last successfully loaded order_date
-- ============================================================

CREATE TABLE IF NOT EXISTS etl_watermark (
    id             INT PRIMARY KEY DEFAULT 1,
    last_processed TIMESTAMP,
    CONSTRAINT single_row CHECK (id = 1)
);

INSERT INTO etl_watermark (id, last_processed)
VALUES (1, '1900-01-01')
ON CONFLICT DO NOTHING;
