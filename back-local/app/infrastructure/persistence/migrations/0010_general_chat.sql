-- General chat persistence. SQLite remains the source of truth; AgentScope
-- agents are recreated for each run and are never serialized here.
CREATE TABLE IF NOT EXISTS chat_conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    summary TEXT,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    model_configuration_id TEXT REFERENCES model_configurations(id) ON DELETE SET NULL,
    message_count INTEGER NOT NULL DEFAULT 0,
    last_message_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES chat_conversations(id) ON DELETE CASCADE,
    sequence INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'COMPLETED',
    token_count INTEGER,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    UNIQUE(conversation_id, sequence)
);

CREATE TABLE IF NOT EXISTS chat_runs (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES chat_conversations(id) ON DELETE CASCADE,
    model_configuration_id TEXT REFERENCES model_configurations(id) ON DELETE SET NULL,
    user_message_id TEXT REFERENCES chat_messages(id) ON DELETE SET NULL,
    assistant_message_id TEXT REFERENCES chat_messages(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'QUEUED',
    web_search_enabled INTEGER NOT NULL DEFAULT 0,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    error_code TEXT,
    error_message TEXT,
    started_at TEXT,
    finished_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_tool_invocations (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES chat_runs(id) ON DELETE CASCADE,
    tool_call_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'RUNNING',
    arguments TEXT NOT NULL DEFAULT '{}',
    result_summary TEXT,
    error_message TEXT,
    started_at TEXT NOT NULL,
    finished_at TEXT
);

CREATE TABLE IF NOT EXISTS chat_context_snapshots (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES chat_conversations(id) ON DELETE CASCADE,
    through_sequence INTEGER NOT NULL,
    summary TEXT NOT NULL,
    estimated_tokens INTEGER,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_attachments (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES chat_conversations(id) ON DELETE CASCADE,
    message_id TEXT REFERENCES chat_messages(id) ON DELETE SET NULL,
    resource_id TEXT,
    file_name TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    mime_type TEXT,
    size_bytes INTEGER,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_chat_conversation_updated
    ON chat_conversations(status, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_chat_message_sequence
    ON chat_messages(conversation_id, sequence);
CREATE INDEX IF NOT EXISTS idx_chat_run_conversation
    ON chat_runs(conversation_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_chat_tool_run
    ON chat_tool_invocations(run_id, started_at);
CREATE INDEX IF NOT EXISTS idx_chat_snapshot_conversation
    ON chat_context_snapshots(conversation_id, through_sequence DESC);
CREATE INDEX IF NOT EXISTS idx_chat_attachment_conversation
    ON chat_attachments(conversation_id, created_at);
