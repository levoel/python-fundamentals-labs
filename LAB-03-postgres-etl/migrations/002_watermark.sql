-- 002_watermark.sql — таблица состояния ETL для инкрементальной загрузки.

CREATE TABLE IF NOT EXISTS etl_watermark (
    repo            TEXT         PRIMARY KEY,
    last_updated_at TIMESTAMPTZ  NOT NULL,
    last_run_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
