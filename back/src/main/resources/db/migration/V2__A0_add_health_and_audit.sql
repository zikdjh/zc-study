-- ============================================================
-- A0 第 2 批：渠道健康检测表 + 审计日志表框架
-- V2__A0_add_health_and_audit.sql
-- 健康数据独立表避免 model_service 主表膨胀（项目硬约束）
-- ============================================================

-- ------------------------------------------------------------
-- T-18：渠道健康检测历史表 t_channel_health
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS t_channel_health (
    id              BIGSERIAL PRIMARY KEY,
    service_id      BIGINT NOT NULL,             -- 关联 t_model_service.id（不加外键避免耦合）
    service_code    VARCHAR(64) NOT NULL,        -- 冗余查询字段
    check_type      VARCHAR(16) NOT NULL,        -- SCHEDULED / MANUAL / BATCH
    check_result    VARCHAR(24) NOT NULL,        -- SUCCESS/FAIL_AUTH/FAIL_TIMEOUT/FAIL_QUOTA/FAIL_PROTOCOL/FAIL_NETWORK/FAIL_UNKNOWN
    latency_ms      BIGINT,
    http_status     INTEGER,
    message         VARCHAR(500),                -- 截断 500 字符
    used_key_id     BIGINT,
    checked_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ch_service_id ON t_channel_health(service_id);
CREATE INDEX IF NOT EXISTS idx_ch_checked_at ON t_channel_health(checked_at);
CREATE INDEX IF NOT EXISTS idx_ch_result ON t_channel_health(check_result);
COMMENT ON TABLE t_channel_health IS '渠道健康检测历史（独立表避免 model_service 主表膨胀）';
COMMENT ON COLUMN t_channel_health.check_type IS 'SCHEDULED定时 / MANUAL手动 / BATCH批量任务';

-- ------------------------------------------------------------
-- T-19：操作审计日志表 t_audit_log（框架，后续管理端落地）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS t_audit_log (
    id              BIGSERIAL PRIMARY KEY,
    user_id         UUID,
    user_account    VARCHAR(64),
    module          VARCHAR(32) NOT NULL,        -- ADMIN_USER / ADMIN_ROLE / MODEL_SERVICE / MODEL_KEY / SEARCH_GLOBAL
    action          VARCHAR(32) NOT NULL,        -- CREATE / UPDATE / DELETE / ENABLE / DISABLE / RESUME / TEST / LOGIN
    target_type     VARCHAR(32),                 -- 被操作实体类型
    target_id       BIGINT,                      -- 被操作实体 ID
    target_label    VARCHAR(256),                -- 被操作实体展示名（冗余）
    before_snapshot JSONB,                       -- 操作前快照（敏感字段自动脱敏）
    after_snapshot  JSONB,                       -- 操作后快照
    ip_address      VARCHAR(64),
    user_agent      VARCHAR(500),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_audit_module_action ON t_audit_log(module, action);
CREATE INDEX IF NOT EXISTS idx_audit_target ON t_audit_log(target_type, target_id);
CREATE INDEX IF NOT EXISTS idx_audit_created ON t_audit_log(created_at);
COMMENT ON TABLE t_audit_log IS '管理端操作审计日志（敏感操作强制留痕）';
