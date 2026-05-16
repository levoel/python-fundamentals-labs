-- 001_init.sql — целевая таблица issues и индекс по (repo, updated_at).

CREATE TABLE IF NOT EXISTS issues (
    id              BIGINT       PRIMARY KEY,
    repo            TEXT         NOT NULL,
    number          INTEGER      NOT NULL,
    title           TEXT         NOT NULL,
    state           TEXT         NOT NULL,
    user_login      TEXT         NOT NULL,
    labels          TEXT[]       NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ  NOT NULL,
    updated_at      TIMESTAMPTZ  NOT NULL,
    closed_at       TIMESTAMPTZ,
    body            TEXT,
    html_url        TEXT         NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_issues_repo_updated ON issues (repo, updated_at DESC);
