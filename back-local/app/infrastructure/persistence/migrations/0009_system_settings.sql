-- Encrypted Local runtime settings (the value column never stores plaintext secrets).
CREATE TABLE IF NOT EXISTS system_settings (
    id TEXT PRIMARY KEY,
    value_cipher TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
