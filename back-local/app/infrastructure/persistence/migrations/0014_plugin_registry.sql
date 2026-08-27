CREATE TABLE IF NOT EXISTS plugin_packages (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, version TEXT NOT NULL, api_version TEXT NOT NULL,
    entrypoint TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'DISABLED', manifest TEXT NOT NULL,
    checksum TEXT, install_path TEXT, error_message TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')), updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS plugin_skills (
    id TEXT PRIMARY KEY, plugin_id TEXT NOT NULL REFERENCES plugin_packages(id) ON DELETE CASCADE,
    skill_id TEXT NOT NULL, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
    input_schema TEXT NOT NULL DEFAULT '{}', output_schema TEXT NOT NULL DEFAULT '{}',
    tools TEXT NOT NULL DEFAULT '[]', confirmation TEXT NOT NULL DEFAULT 'never', enabled INTEGER NOT NULL DEFAULT 1,
    UNIQUE(plugin_id, skill_id)
);
CREATE TABLE IF NOT EXISTS plugin_permissions (
    id TEXT PRIMARY KEY, plugin_id TEXT NOT NULL REFERENCES plugin_packages(id) ON DELETE CASCADE,
    permission TEXT NOT NULL, granted INTEGER NOT NULL DEFAULT 0, source TEXT NOT NULL DEFAULT 'manifest',
    UNIQUE(plugin_id, permission)
);
CREATE TABLE IF NOT EXISTS skill_runs (
    id TEXT PRIMARY KEY, plugin_id TEXT NOT NULL, skill_id TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'QUEUED',
    requested_permissions TEXT NOT NULL DEFAULT '[]', tool_calls TEXT NOT NULL DEFAULT '[]', error_message TEXT,
    started_at TEXT, finished_at TEXT, created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_plugin_packages_status ON plugin_packages(status);
CREATE INDEX IF NOT EXISTS idx_plugin_skills_plugin ON plugin_skills(plugin_id);
CREATE INDEX IF NOT EXISTS idx_skill_runs_created ON skill_runs(created_at DESC);
