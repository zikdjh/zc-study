-- Register the local SearXNG instance. It is keyless and keeps its endpoint application-owned.
INSERT INTO t_model_service
    (service_code, service_name, protocol, base_url, service_group, priority, weight,
     timeout_ms, max_retries, key_strategy, auto_ban, status, affinity_ttl, created_at, updated_at)
VALUES
    ('SEARXNG', '本地 SearXNG', 'SEARXNG', 'http://localhost:8180', 'SEARCH', 'P1', 75,
     30000, 2, 'POLLING', TRUE, 'ENABLED', 1800, NOW(), NOW())
ON CONFLICT (service_code) DO UPDATE SET
    service_name = EXCLUDED.service_name, protocol = EXCLUDED.protocol,
    base_url = EXCLUDED.base_url, service_group = EXCLUDED.service_group,
    priority = EXCLUDED.priority, weight = EXCLUDED.weight, updated_at = NOW();
