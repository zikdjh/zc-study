-- Context limits are configured per LLM model instance and measured in tokens.
ALTER TABLE model_configurations ADD COLUMN context_window INTEGER;
ALTER TABLE model_configurations ADD COLUMN compression_context_window INTEGER;

UPDATE model_configurations
SET context_window = 128000,
    compression_context_window = 96000
WHERE category = 'LLM';
