-- LLM model instances declare whether they accept image content in prompts.
ALTER TABLE model_configurations ADD COLUMN supports_images INTEGER NOT NULL DEFAULT 0;
