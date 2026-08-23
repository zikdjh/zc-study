-- Structured chat content blocks. The legacy content column remains available
-- for model context construction and backward compatibility.
ALTER TABLE chat_messages
ADD COLUMN content_parts TEXT NOT NULL DEFAULT '[]';
