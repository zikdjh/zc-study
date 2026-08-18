-- Fixed search provider catalog. API keys remain encrypted in t_model_key.

UPDATE t_search_global_config
SET primary_engine = CASE
    WHEN UPPER(primary_engine) LIKE '%TAVILY%' THEN 'TAVILY'
    WHEN UPPER(primary_engine) LIKE '%DOUBAO%' OR UPPER(primary_engine) LIKE '%VOLC%' THEN 'DOUBAO'
    WHEN UPPER(primary_engine) LIKE '%EXA%' THEN 'EXA'
    WHEN UPPER(primary_engine) LIKE '%QUERIT%' THEN 'QUERIT'
    WHEN UPPER(primary_engine) LIKE '%FIRECRAWL%' THEN 'FIRECRAWL'
    ELSE 'ANYSEARCH'
END, updated_at = NOW();

-- Ensure canonical rows exist before moving keys, so every historical service row can be merged safely.
INSERT INTO t_model_service
    (service_code, service_name, protocol, base_url, service_group, priority, weight,
     timeout_ms, max_retries, key_strategy, auto_ban, status, affinity_ttl, created_at, updated_at)
VALUES
    ('ANYSEARCH', 'AnySearch', 'ANYSEARCH', 'https://api.anysearch.com', 'SEARCH', 'P0', 100, 30000, 2, 'POLLING', TRUE, 'ENABLED', 1800, NOW(), NOW()),
    ('TAVILY', 'Tavily', 'TAVILY', 'https://api.tavily.com', 'SEARCH', 'P1', 90, 30000, 2, 'POLLING', TRUE, 'ENABLED', 1800, NOW(), NOW()),
    ('EXA', 'Exa', 'EXA', 'https://api.exa.ai', 'SEARCH', 'P1', 80, 30000, 2, 'POLLING', TRUE, 'ENABLED', 1800, NOW(), NOW()),
    ('QUERIT', 'Querit', 'QUERIT', 'https://api.querit.ai', 'SEARCH', 'P2', 70, 30000, 2, 'POLLING', TRUE, 'ENABLED', 1800, NOW(), NOW()),
    ('FIRECRAWL', 'Firecrawl', 'FIRECRAWL', 'https://api.firecrawl.dev', 'SEARCH', 'P2', 60, 30000, 2, 'POLLING', TRUE, 'ENABLED', 1800, NOW(), NOW()),
    ('DOUBAO', '豆包搜索', 'DOUBAO', 'https://open.feedcoopapi.com', 'SEARCH', 'P1', 85, 30000, 2, 'POLLING', TRUE, 'ENABLED', 1800, NOW(), NOW())
ON CONFLICT (service_code) DO UPDATE SET
    service_name = EXCLUDED.service_name, protocol = EXCLUDED.protocol, base_url = EXCLUDED.base_url,
    service_group = EXCLUDED.service_group, priority = EXCLUDED.priority, weight = EXCLUDED.weight, updated_at = NOW();

-- Merge all historical rows by protocol, including rows with custom/legacy service_code values.
UPDATE t_model_key k SET service_id = canonical.id
FROM t_model_service legacy
JOIN t_model_service canonical ON canonical.service_code = UPPER(legacy.protocol)
WHERE k.service_id = legacy.id
  AND legacy.service_group = 'SEARCH'
  AND legacy.service_code <> UPPER(legacy.protocol)
  AND UPPER(legacy.protocol) IN ('ANYSEARCH','TAVILY','EXA','QUERIT','FIRECRAWL','DOUBAO');

-- Remove retired Bocha and duplicate/non-catalog search rows after their keys were moved.
DELETE FROM t_model_service
WHERE service_group = 'SEARCH'
  AND (UPPER(protocol) = 'BOCHA'
       OR service_code NOT IN ('ANYSEARCH','TAVILY','EXA','QUERIT','FIRECRAWL','DOUBAO'));

UPDATE t_search_global_config
SET primary_engine = 'ANYSEARCH', updated_at = NOW()
WHERE primary_engine IS NULL
   OR primary_engine NOT IN ('ANYSEARCH','TAVILY','EXA','QUERIT','FIRECRAWL','DOUBAO');
