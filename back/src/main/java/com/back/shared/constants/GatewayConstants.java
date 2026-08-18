package com.back.shared.constants;

/**
 * 网关/搜索配置模块常量
 */
public final class GatewayConstants {

    private GatewayConstants() {}

    // ============================================================
    // 渠道分组
    // ============================================================
    public static final String GROUP_SEARCH = "SEARCH";
    public static final String GROUP_LLM = "LLM";
    public static final String GROUP_EMBEDDING = "EMBEDDING";
    public static final String GROUP_IMAGE = "IMAGE";
    public static final String GROUP_AUDIO = "AUDIO";
    public static final String GROUP_RERANK = "RERANK";

    // ============================================================
    // 搜索引擎协议编码（与 t_model_service.protocol 对应）
    // ============================================================
    public static final String ENGINE_ANYSEARCH = "ANYSEARCH";
    public static final String ENGINE_DOUBAO = "DOUBAO";
    public static final String ENGINE_TAVILY = "TAVILY";
    public static final String ENGINE_EXA = "EXA";
    public static final String ENGINE_QUERIT = "QUERIT";
    public static final String ENGINE_FIRECRAWL = "FIRECRAWL";
    public static final String ENGINE_SEARXNG = "SEARXNG";

    // ============================================================
    // 状态值
    // ============================================================
    public static final String STATUS_ENABLED = "ENABLED";
    public static final String STATUS_DISABLED_MANUAL = "DISABLED_MANUAL";
    public static final String STATUS_DISABLED_AUTO = "DISABLED_AUTO";
    public static final String STATUS_DISABLED_QUOTA = "DISABLED_QUOTA";

    // ============================================================
    // Key 策略
    // ============================================================
    public static final String KEY_STRATEGY_RANDOM = "RANDOM";
    public static final String KEY_STRATEGY_POLLING = "POLLING";

    // ============================================================
    // 优先级
    // ============================================================
    public static final String PRIORITY_P0 = "P0";
    public static final String PRIORITY_P1 = "P1";
    public static final String PRIORITY_P2 = "P2";

    // ============================================================
    // 加密前缀
    // ============================================================
    public static final String ENC_PREFIX = "ENC:";

    // ============================================================
    // 同层加权随机：基础权重偏移（避免权重 0 永不命中）
    // ============================================================
    public static final int WEIGHT_BASE_OFFSET = 10;

    // ============================================================
    // 亲和性缓存 key 前缀（Redis / Caffeine）
    // ============================================================
    public static final String AFFINITY_CACHE_PREFIX = "gw:affinity:";

    // ============================================================
    // 搜索全局配置单例 ID
    // ============================================================
    public static final Long SEARCH_GLOBAL_CONFIG_ID = 1L;

    // ============================================================
    // 健康检测默认参数
    // ============================================================
    public static final int DEFAULT_FAIL_THRESHOLD = 3;
    public static final int DEFAULT_INTERVAL_MINUTES = 10;
    public static final int DEFAULT_CONCURRENCY = 5;
    public static final int DEFAULT_RETAIN_DAYS = 30;

    // ============================================================
    // 交叉验证默认值
    // ============================================================
    public static final int DEFAULT_CROSS_VALIDATE_MIN_AGREE = 2;
    public static final double DEFAULT_CROSS_VALIDATE_COSINE_THR = 0.92;
}
