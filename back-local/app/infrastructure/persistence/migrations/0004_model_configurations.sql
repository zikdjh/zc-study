-- One model instance owns one endpoint, model id and encrypted API key.
CREATE TABLE IF NOT EXISTS model_configurations (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    adapter_id TEXT NOT NULL,
    protocol TEXT,
    base_url TEXT NOT NULL,
    model_id TEXT NOT NULL,
    api_key_cipher TEXT,
    enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_model_config_category
    ON model_configurations(category, enabled, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_model_config_adapter
    ON model_configurations(adapter_id, updated_at DESC);
