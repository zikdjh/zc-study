-- Retryable derived-index work. SQLite resources remain the source of truth.
CREATE TABLE resource_index_jobs (
    id TEXT PRIMARY KEY,
    resource_id TEXT NOT NULL,
    operation TEXT NOT NULL CHECK (operation IN ('UPSERT', 'DELETE')),
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')),
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_resource_index_jobs_status_created
    ON resource_index_jobs(status, created_at);

CREATE INDEX idx_resource_index_jobs_resource
    ON resource_index_jobs(resource_id, updated_at);
