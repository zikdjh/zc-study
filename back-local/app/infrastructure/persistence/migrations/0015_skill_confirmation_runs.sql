ALTER TABLE chat_runs ADD COLUMN skill_ids TEXT NOT NULL DEFAULT '[]';
ALTER TABLE skill_runs ADD COLUMN chat_run_id TEXT REFERENCES chat_runs(id) ON DELETE CASCADE;
CREATE INDEX IF NOT EXISTS idx_skill_runs_chat_run ON skill_runs(chat_run_id, created_at DESC);
