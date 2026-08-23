-- OpenAI-compatible models choose the upstream request/response contract explicitly.
ALTER TABLE model_configurations ADD COLUMN api_format TEXT;

UPDATE model_configurations
SET api_format = 'CHAT_COMPLETIONS'
WHERE protocol = 'OPENAI' AND api_format IS NULL;
