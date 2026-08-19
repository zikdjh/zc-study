-- Resource library fields for generated documents, images and videos.
-- The migration is additive so existing learning resources remain readable.

ALTER TABLE knowledge_resources ADD COLUMN origin TEXT NOT NULL DEFAULT 'GENERATED';
ALTER TABLE knowledge_resources ADD COLUMN status TEXT NOT NULL DEFAULT 'ACTIVE';
ALTER TABLE knowledge_resources ADD COLUMN thumbnail_path TEXT;
ALTER TABLE knowledge_resources ADD COLUMN folder TEXT;
ALTER TABLE knowledge_resources ADD COLUMN tags TEXT NOT NULL DEFAULT '[]';
ALTER TABLE knowledge_resources ADD COLUMN page_count INTEGER;
ALTER TABLE knowledge_resources ADD COLUMN duration_seconds INTEGER;
ALTER TABLE knowledge_resources ADD COLUMN is_favorite INTEGER NOT NULL DEFAULT 0;
ALTER TABLE knowledge_resources ADD COLUMN generated_at TEXT;
ALTER TABLE knowledge_resources ADD COLUMN archived_at TEXT;

CREATE INDEX IF NOT EXISTS idx_knowledge_resources_status ON knowledge_resources(status, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_knowledge_resources_origin ON knowledge_resources(origin, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_knowledge_resources_folder ON knowledge_resources(folder, updated_at DESC);
