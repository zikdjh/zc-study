-- ============================================================
-- A0 第 1 批：管理端核心表（Web 版 PG 专用）
-- 包含：t_model_service / t_model_key / t_search_global_config
-- 搜索引擎配置通过 service_group = 'SEARCH' 纳入统一 t_model_service 表
-- ============================================================

-- ------------------------------------------------------------
-- T-10：模型服务渠道配置表 t_model_service
-- LLM/EMBEDDING/SEARCH/IMAGE/AUDIO/RERANK 统一本表管理
-- 搜索引擎：protocol = ANYSEARCH/BOCHA/DOUBAO/TAVILY, service_group = 'SEARCH'
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS t_model_service (
    id              BIGSERIAL PRIMARY KEY,
    service_code    VARCHAR(64) NOT NULL UNIQUE,   -- 业务编码：如 glm-4-plus / anysearch-default
    service_name    VARCHAR(128) NOT NULL,          -- 显示名称
    protocol        VARCHAR(32) NOT NULL,           -- 上游协议：OPENAI/ANTHROPIC/GEMINI/QWEN/GLM/OLLAMA/ANYSEARCH/BOCHA/DOUBAO/TAVILY
    base_url        VARCHAR(512) NOT NULL,          -- 上游 Base URL
    service_group   VARCHAR(32) NOT NULL DEFAULT 'LLM',   -- LLM/EMBEDDING/SEARCH/IMAGE/AUDIO/RERANK
    priority        VARCHAR(4) NOT NULL DEFAULT 'P1',     -- P0(主力)/P1(备用)/P2(兜底)
    weight          INTEGER NOT NULL DEFAULT 50,    -- 同层权重（+10 基础避免 0）
    model_mapping   JSONB,                          -- 模型名映射：{"gpt-4o-mini":"deepseek-chat", ...}
    extra_config    JSONB,                          -- 扩展配置：搜索引擎 ak/sk、特殊 header 等
                                                    -- 搜索 Doubao 示例：{"ak":"xxx","sk":"xxx"}
    timeout_ms      INTEGER NOT NULL DEFAULT 30000,
    max_retries     INTEGER NOT NULL DEFAULT 2,
    key_strategy    VARCHAR(16) NOT NULL DEFAULT 'POLLING',  -- RANDOM/POLLING
    auto_ban        BOOLEAN NOT NULL DEFAULT TRUE,
    status          VARCHAR(16) NOT NULL DEFAULT 'ENABLED',
                    -- ENABLED/DISABLED_MANUAL/DISABLED_AUTO
    affinity_ttl    INTEGER NOT NULL DEFAULT 1800,
    created_by      UUID,
    updated_by      UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ms_group ON t_model_service(service_group);
CREATE INDEX IF NOT EXISTS idx_ms_protocol ON t_model_service(protocol);
CREATE INDEX IF NOT EXISTS idx_ms_status ON t_model_service(status);
COMMENT ON TABLE t_model_service IS '模型服务渠道配置表（Web版唯一数据源，service_group=SEARCH 为搜索引擎）';
COMMENT ON COLUMN t_model_service.extra_config IS '扩展配置 JSON：Doubao 搜索存 ak/sk，其他引擎存自定义参数';

-- ------------------------------------------------------------
-- T-11：多 Key 明细表 t_model_key
-- API Key 统一走本表；AES-256-GCM 加密，密文带 ENC: 前缀
-- 搜索引擎 api_key 存本表；Doubao 的 ak/sk 放主表 extra_config
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS t_model_key (
    id              BIGSERIAL PRIMARY KEY,
    service_id      BIGINT NOT NULL REFERENCES t_model_service(id) ON DELETE CASCADE,
    key_label       VARCHAR(64),
    api_key_cipher  TEXT NOT NULL,                  -- AES-256-GCM，密文 ENC: 前缀
    key_status      VARCHAR(16) NOT NULL DEFAULT 'ENABLED',
                    -- ENABLED/DISABLED_MANUAL/DISABLED_AUTO/DISABLED_QUOTA
    quota_used      BIGINT NOT NULL DEFAULT 0,
    quota_limit     BIGINT,
    last_used_at    TIMESTAMPTZ,
    last_fail_at    TIMESTAMPTZ,
    fail_count      INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_mk_service_id ON t_model_key(service_id);
CREATE INDEX IF NOT EXISTS idx_mk_status ON t_model_key(key_status);
COMMENT ON TABLE t_model_key IS '单渠道多 API Key 明细表；删除单 Key 仅禁用该 Key，不影响渠道其他 Key';

-- ------------------------------------------------------------
-- 搜索全局配置表 t_search_global_config（单例表，仅 1 行记录）
-- 原 app.search.routing-strategy / primary-engine / cross-validate
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS t_search_global_config (
    id                          BIGSERIAL PRIMARY KEY,
    routing_strategy            VARCHAR(32) NOT NULL DEFAULT 'AGENT_DIRECTED',
                                -- AGENT_DIRECTED / PRIMARY_ONLY / ROUND_ROBIN / WEIGHTED
    primary_engine              VARCHAR(32) NOT NULL DEFAULT 'ANYSEARCH',
                                -- 对应 t_model_service.service_code 的搜索引擎
    cross_validate_enabled      BOOLEAN NOT NULL DEFAULT TRUE,
    cross_validate_min_agree    INTEGER NOT NULL DEFAULT 2,
    cross_validate_cosine_thr   DOUBLE PRECISION NOT NULL DEFAULT 0.92,
    updated_by                  UUID,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE t_search_global_config IS '搜索全局配置（单例表）：路由策略、主引擎、交叉验证参数';

-- 插入默认的搜索全局配置行（单例表，固定 id=1）
INSERT INTO t_search_global_config (id) VALUES (1)
ON CONFLICT (id) DO NOTHING;

-- ============================================================
-- 初始化 4 个搜索引擎默认渠道（service_group='SEARCH'）
-- 管理员后续在管理端修改 base_url / api_key / ak/sk
-- 注意：api_key 留空，由管理员通过管理端配置（AES 加密写入 t_model_key）
-- ============================================================

-- AnySearch 搜索引擎（默认主引擎 P0）
INSERT INTO t_model_service (
    service_code, service_name, protocol, base_url,
    service_group, priority, weight, status, created_at, updated_at
) VALUES (
    'anysearch-default', 'AnySearch 通用搜索', 'ANYSEARCH',
    'https://api.anysearch.com',
    'SEARCH', 'P0', 80, 'ENABLED', NOW(), NOW()
) ON CONFLICT (service_code) DO NOTHING;

-- Bocha 搜索引擎（国内合规）
-- 文档：https://open.bochaai.com  Base: https://api.bochaai.com (域名无点)
-- 搜索端点：POST /v1/web-search  POST /v1/ai-search
INSERT INTO t_model_service (
    service_code, service_name, protocol, base_url,
    service_group, priority, weight, status, created_at, updated_at
) VALUES (
    'bocha-default', 'Bocha 搜索（国内合规）', 'BOCHA',
    'https://api.bochaai.com',
    'SEARCH', 'P1', 50, 'ENABLED', NOW(), NOW()
) ON CONFLICT (service_code) DO NOTHING;

-- 豆包（火山引擎）搜索 - 官方支持 2 种接入：
--   (1) API Key 接入（推荐，控制台创建 Key）：
--       Base=https://open.feedcoopapi.com   端点=POST /search_api/web_search
--       鉴权=Authorization: Bearer <API_KEY>  (Key 写入 t_model_key)
--   (2) IAM AK/SK 签名接入（主/子账号权限更细）：
--       Base=https://mercury.volcengineapi.com   端点=POST ?Action=WebSearch&Version=2025-01-01
--       鉴权=SignerV4，ServiceName=volc_torchlight_api  (AK/SK 存 extra_config)
-- 默认按【API Key 接入】预置；如需切换到 AK/SK，请在管理端修改 base_url + 额外配置
-- 文档：https://www.volcengine.com/docs/87772/2272953
INSERT INTO t_model_service (
    service_code, service_name, protocol, base_url,
    service_group, priority, weight, extra_config, status,
    created_at, updated_at
) VALUES (
    'doubao-search', '豆包（火山）搜索', 'DOUBAO',
    'https://open.feedcoopapi.com',
    'SEARCH', 'P1', 50,
    '{"ak":"","sk":"","auth_mode":"API_KEY"}'::JSONB,
    'ENABLED', NOW(), NOW()
) ON CONFLICT (service_code) DO NOTHING;

-- Tavily 搜索引擎（国际通用）
INSERT INTO t_model_service (
    service_code, service_name, protocol, base_url,
    service_group, priority, weight, status, created_at, updated_at
) VALUES (
    'tavily-default', 'Tavily 搜索', 'TAVILY',
    'https://api.tavily.com',
    'SEARCH', 'P1', 40, 'ENABLED', NOW(), NOW()
) ON CONFLICT (service_code) DO NOTHING;
