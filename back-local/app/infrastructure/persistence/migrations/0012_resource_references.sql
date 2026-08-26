-- URL-first resource indexing for remote images, videos, articles and posts.
ALTER TABLE knowledge_resources ADD COLUMN storage_mode TEXT NOT NULL DEFAULT 'REMOTE_REFERENCE';
ALTER TABLE knowledge_resources ADD COLUMN source_url TEXT;
ALTER TABLE knowledge_resources ADD COLUMN canonical_url TEXT;
ALTER TABLE knowledge_resources ADD COLUMN source_site TEXT;
ALTER TABLE knowledge_resources ADD COLUMN author TEXT;
ALTER TABLE knowledge_resources ADD COLUMN published_at TEXT;
ALTER TABLE knowledge_resources ADD COLUMN preview_url TEXT;

UPDATE knowledge_resources
SET storage_mode = 'LOCAL_FILE'
WHERE relative_path IS NOT NULL AND trim(relative_path) <> '';

CREATE INDEX IF NOT EXISTS idx_knowledge_resources_storage_mode
    ON knowledge_resources(storage_mode, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_knowledge_resources_canonical_url
    ON knowledge_resources(canonical_url);
