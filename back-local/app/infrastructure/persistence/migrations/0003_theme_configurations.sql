-- Local custom theme configurations. The selected theme id is a frontend cache only.

CREATE TABLE IF NOT EXISTS theme_configurations (
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    tokens TEXT NOT NULL DEFAULT '{}',
    background TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_theme_configurations_updated
    ON theme_configurations(updated_at DESC);
