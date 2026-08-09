-- ============================================================
-- A0 第 3 批：搜索引擎 Provider 对齐官方文档
--   1. 修正 AnySearch / Bocha / Doubao 三家 base_url 与端点描述（兼容旧 V1 的 ON CONFLICT DO NOTHING）
--   2. 给 Bocha / AnySearch / Tavily 的 base_url 末尾加上路径提示注释（通过更新现有行覆盖）
--   3. 为 Doubao 补充 auth_mode 字段（若旧数据缺少），默认走推荐的 API_KEY 模式
-- 注：只改搜索引擎行 (service_group='SEARCH')
-- ============================================================

-- 1. AnySearch：官方文档 https://www.anysearch.com/docs
--    BaseURL: https://api.anysearch.com    端点: POST /v1/search
UPDATE t_model_service
SET base_url   = 'https://api.anysearch.com',
    extra_config = COALESCE(extra_config, '{}'::JSONB) || '{"endpoint":"/v1/search","method":"POST","auth":"BEARER_OR_ANONYMOUS"}'::JSONB,
    updated_at   = NOW()
WHERE service_group = 'SEARCH'
  AND protocol       = 'ANYSEARCH'
  AND (base_url <> 'https://api.anysearch.com' OR extra_config IS NULL);

-- 2. Bocha：官方 https://open.bochaai.com
--    BaseURL: https://api.bochaai.com   端点: POST /v1/web-search  或  POST /v1/ai-search
UPDATE t_model_service
SET base_url   = 'https://api.bochaai.com',
    extra_config = COALESCE(extra_config, '{}'::JSONB) || '{"endpoint":"/v1/web-search","endpoint_ai":"/v1/ai-search","method":"POST","auth":"BEARER"}'::JSONB,
    updated_at   = NOW()
WHERE service_group = 'SEARCH'
  AND protocol       = 'BOCHA'
  AND (base_url <> 'https://api.bochaai.com' OR extra_config IS NULL);

-- 3. Doubao：官方两种接入（推荐 API_KEY 模式）
--    (1) API_KEY 接入（默认）  Base=https://open.feedcoopapi.com  端点=POST /search_api/web_search
--    (2) IAM AK/SK 签名       Base=https://mercury.volcengineapi.com  端点=POST ?Action=WebSearch&Version=2025-01-01
--    本迁移保留旧 DB 里 base_url 为 mercury/ark 的用户不动；其他用户统一迁移到 API_KEY 推荐模式
UPDATE t_model_service
SET base_url   = 'https://open.feedcoopapi.com',
    extra_config =
        CASE
            WHEN extra_config IS NULL THEN '{"auth_mode":"API_KEY","endpoint":"/search_api/web_search","method":"POST","ak":"","sk":""}'::JSONB
            ELSE extra_config ||
                 CASE
                     WHEN extra_config->>'auth_mode' IS NULL
                          OR extra_config->>'auth_mode' = '' THEN '{"auth_mode":"API_KEY"}'::JSONB
                     ELSE '{}'::JSONB
                 END ||
                 CASE
                     WHEN extra_config->>'endpoint' IS NULL
                          OR extra_config->>'endpoint' = '' THEN '{"endpoint":"/search_api/web_search"}'::JSONB
                     ELSE '{}'::JSONB
                 END
        END,
    updated_at = NOW()
WHERE service_group = 'SEARCH'
  AND protocol       = 'DOUBAO'
  AND base_url NOT IN ('https://mercury.volcengineapi.com', 'https://ark.cn-beijing.volces.com');

-- 4. Tavily：官方 https://docs.tavily.com/documentation/api-reference/endpoint/search
--    BaseURL: https://api.tavily.com   端点: POST /search   鉴权: body.api_key 或 Authorization:Bearer
UPDATE t_model_service
SET base_url   = 'https://api.tavily.com',
    extra_config = COALESCE(extra_config, '{}'::JSONB) || '{"endpoint":"/search","method":"POST","auth":"BEARER_OR_BODY"}'::JSONB,
    updated_at   = NOW()
WHERE service_group = 'SEARCH'
  AND protocol       = 'TAVILY'
  AND (base_url <> 'https://api.tavily.com' OR extra_config IS NULL);
