-- Embedding model instances declare the largest vector dimension they can return.
ALTER TABLE model_configurations ADD COLUMN max_dimension INTEGER;

UPDATE model_configurations
SET max_dimension = 1024
WHERE category = 'EMBEDDING'
  AND model_id = 'BAAI/bge-m3'
  AND max_dimension IS NULL;
