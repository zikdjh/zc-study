-- Local SQLite baseline for the profile-centered learning workspace.
-- JSON-like values are TEXT and must be encoded by the persistence adapter.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS profile_categories (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    built_in INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS learning_profiles (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    summary TEXT,
    category_id TEXT REFERENCES profile_categories(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    version INTEGER NOT NULL DEFAULT 1,
    dimensions TEXT NOT NULL DEFAULT '{}',
    stats TEXT NOT NULL DEFAULT '{}',
    last_conversation_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_learning_profiles_category ON learning_profiles(category_id);
CREATE INDEX IF NOT EXISTS idx_learning_profiles_status ON learning_profiles(status);

CREATE TABLE IF NOT EXISTS learning_conversations (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES learning_profiles(id) ON DELETE CASCADE,
    kind TEXT NOT NULL DEFAULT 'PROFILE_BUILDING',
    title TEXT,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    message_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_learning_conversations_profile ON learning_conversations(profile_id);

CREATE TABLE IF NOT EXISTS conversation_messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES learning_conversations(id) ON DELETE CASCADE,
    sequence INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    UNIQUE (conversation_id, sequence)
);
CREATE INDEX IF NOT EXISTS idx_conversation_messages_created ON conversation_messages(conversation_id, sequence);

CREATE TABLE IF NOT EXISTS profile_signals (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES learning_profiles(id) ON DELETE CASCADE,
    message_id TEXT REFERENCES conversation_messages(id) ON DELETE SET NULL,
    dimension TEXT NOT NULL,
    value TEXT NOT NULL DEFAULT '{}',
    confidence REAL NOT NULL DEFAULT 0,
    evidence TEXT,
    operation TEXT NOT NULL DEFAULT 'UPSERT',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_profile_signals_dimension ON profile_signals(profile_id, dimension, created_at);

CREATE TABLE IF NOT EXISTS profile_snapshots (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES learning_profiles(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    dimensions TEXT NOT NULL DEFAULT '{}',
    change_reason TEXT,
    source_message_id TEXT REFERENCES conversation_messages(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL,
    UNIQUE (profile_id, version)
);
CREATE INDEX IF NOT EXISTS idx_profile_snapshots_profile ON profile_snapshots(profile_id, version DESC);

CREATE TABLE IF NOT EXISTS learning_paths (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES learning_profiles(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'DRAFT',
    progress_percent REAL NOT NULL DEFAULT 0,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_learning_paths_profile ON learning_paths(profile_id, status);

CREATE TABLE IF NOT EXISTS learning_path_nodes (
    id TEXT PRIMARY KEY,
    path_id TEXT NOT NULL REFERENCES learning_paths(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    knowledge_point TEXT,
    position INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING',
    progress_percent REAL NOT NULL DEFAULT 0,
    prerequisites TEXT NOT NULL DEFAULT '[]',
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (path_id, position)
);

CREATE TABLE IF NOT EXISTS knowledge_resources (
    id TEXT PRIMARY KEY,
    resource_type TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT,
    content TEXT,
    relative_path TEXT,
    sha256 TEXT,
    mime_type TEXT,
    size_bytes INTEGER,
    source_agent TEXT,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_knowledge_resources_type ON knowledge_resources(resource_type, created_at DESC);

CREATE TABLE IF NOT EXISTS profile_resource_links (
    profile_id TEXT NOT NULL REFERENCES learning_profiles(id) ON DELETE CASCADE,
    resource_id TEXT NOT NULL REFERENCES knowledge_resources(id) ON DELETE CASCADE,
    relation TEXT NOT NULL DEFAULT 'RELATED',
    created_at TEXT NOT NULL,
    PRIMARY KEY (profile_id, resource_id)
);

CREATE TABLE IF NOT EXISTS tutor_sessions (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES learning_profiles(id) ON DELETE CASCADE,
    conversation_id TEXT REFERENCES learning_conversations(id) ON DELETE SET NULL,
    topic TEXT,
    mode TEXT NOT NULL DEFAULT 'SOCRATIC',
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    context TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tutor_sessions_profile ON tutor_sessions(profile_id, status);

CREATE TABLE IF NOT EXISTS assessment_reports (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES learning_profiles(id) ON DELETE CASCADE,
    assessment_type TEXT NOT NULL,
    scores TEXT NOT NULL DEFAULT '{}',
    recommendations TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_assessment_reports_profile ON assessment_reports(profile_id, created_at DESC);
