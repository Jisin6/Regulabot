CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id          SERIAL PRIMARY KEY,
    title       TEXT NOT NULL,
    source_file TEXT NOT NULL UNIQUE,
    issuer      TEXT,            -- RBI / SEBI
    year        INT,
    ingested_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
    id         BIGSERIAL PRIMARY KEY,
    doc_id     INT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page       INT NOT NULL,
    chunk_idx  INT NOT NULL,
    content    TEXT NOT NULL,
    embedding  vector(384) NOT NULL,
    tsv        tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    UNIQUE (doc_id, page, chunk_idx)
);

CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw
    ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS chunks_tsv_gin ON chunks USING gin (tsv);

CREATE TABLE IF NOT EXISTS query_log (
    id           BIGSERIAL PRIMARY KEY,
    asked_at     TIMESTAMPTZ DEFAULT now(),
    question     TEXT NOT NULL,
    chunk_ids    BIGINT[],
    answered     BOOLEAN,
    retrieval_ms INT,
    llm_ms       INT,
    total_ms     INT
);
