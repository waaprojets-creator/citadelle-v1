-- Citadelle Phase 0 — Schéma Supabase
-- À exécuter dans SQL Editor de Supabase après activation de l'extension pgvector

CREATE EXTENSION IF NOT EXISTS vector;

-- Faits immuables (append-only)
CREATE TABLE IF NOT EXISTS facts (
  id BIGSERIAL PRIMARY KEY,
  ts TIMESTAMPTZ DEFAULT now(),
  source TEXT NOT NULL,
  kind TEXT NOT NULL,
  payload JSONB NOT NULL,
  embedding VECTOR(384)
);
CREATE INDEX IF NOT EXISTS idx_facts_ts ON facts(ts DESC);
CREATE INDEX IF NOT EXISTS idx_facts_emb ON facts USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Croyances mutables (interprétations versionnées par confidence)
CREATE TABLE IF NOT EXISTS beliefs (
  id BIGSERIAL PRIMARY KEY,
  key TEXT UNIQUE NOT NULL,
  value JSONB NOT NULL,
  updated_at TIMESTAMPTZ DEFAULT now(),
  confidence REAL DEFAULT 0.5
);

-- Mémoire épisodique (apprentissage)
CREATE TABLE IF NOT EXISTS episodes (
  id BIGSERIAL PRIMARY KEY,
  ts TIMESTAMPTZ DEFAULT now(),
  task_kind TEXT NOT NULL,
  context JSONB NOT NULL,
  action JSONB NOT NULL,
  outcome JSONB NOT NULL,
  score REAL NOT NULL,
  verified_by TEXT,
  embedding VECTOR(384)
);
CREATE INDEX IF NOT EXISTS idx_episodes_emb ON episodes USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
CREATE INDEX IF NOT EXISTS idx_episodes_score ON episodes(task_kind, score DESC);

-- Function : recherche sémantique d'épisodes similaires
CREATE OR REPLACE FUNCTION match_episodes(
  query_embedding VECTOR(384),
  match_task_kind TEXT,
  match_count INT DEFAULT 5
)
RETURNS TABLE (
  id BIGINT,
  task_kind TEXT,
  context JSONB,
  action JSONB,
  outcome JSONB,
  score REAL,
  similarity REAL
)
LANGUAGE SQL STABLE
AS $$
  SELECT
    e.id, e.task_kind, e.context, e.action, e.outcome, e.score,
    1 - (e.embedding <=> query_embedding) AS similarity
  FROM episodes e
  WHERE e.task_kind = match_task_kind
  ORDER BY e.embedding <=> query_embedding
  LIMIT match_count;
$$;

-- Function : recherche sémantique de faits
CREATE OR REPLACE FUNCTION match_facts(
  query_embedding VECTOR(384),
  match_count INT DEFAULT 5
)
RETURNS TABLE (
  id BIGINT,
  source TEXT,
  kind TEXT,
  payload JSONB,
  similarity REAL
)
LANGUAGE SQL STABLE
AS $$
  SELECT
    f.id, f.source, f.kind, f.payload,
    1 - (f.embedding <=> query_embedding) AS similarity
  FROM facts f
  WHERE f.embedding IS NOT NULL
  ORDER BY f.embedding <=> query_embedding
  LIMIT match_count;
$$;
