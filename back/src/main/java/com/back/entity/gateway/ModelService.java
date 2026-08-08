package com.back.entity.gateway;

import jakarta.persistence.*;
import lombok.Data;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.time.OffsetDateTime;
import java.util.Map;
import java.util.UUID;

/**
 * 模型服务渠道配置表（T-10）
 * LLM/EMBEDDING/SEARCH/IMAGE/AUDIO/RERANK 统一本表管理
 * 搜索引擎通过 service_group = 'SEARCH' + protocol = ANYSEARCH/BOCHA/DOUBAO/TAVILY 区分
 */
@Data
@Entity
@Table(name = "t_model_service", indexes = {
        @Index(name = "idx_ms_group", columnList = "serviceGroup"),
        @Index(name = "idx_ms_protocol", columnList = "protocol"),
        @Index(name = "idx_ms_status", columnList = "status")
})
public class ModelService {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /** 业务编码：如 glm-4-plus / anysearch-default（唯一） */
    @Column(name = "service_code", nullable = false, length = 64, unique = true)
    private String serviceCode;

    /** 显示名称 */
    @Column(name = "service_name", nullable = false, length = 128)
    private String serviceName;

    /** 上游协议：OPENAI/ANTHROPIC/GEMINI/QWEN/GLM/OLLAMA/ANYSEARCH/BOCHA/DOUBAO/TAVILY */
    @Column(name = "protocol", nullable = false, length = 32)
    private String protocol;

    /** 上游 Base URL */
    @Column(name = "base_url", nullable = false, length = 512)
    private String baseUrl;

    /** 服务分组：LLM/EMBEDDING/SEARCH/IMAGE/AUDIO/RERANK */
    @Column(name = "service_group", nullable = false, length = 32)
    private String serviceGroup = "LLM";

    /** 优先级：P0(主力)/P1(备用)/P2(兜底) */
    @Column(name = "priority", nullable = false, length = 4)
    private String priority = "P1";

    /** 同层权重（+10 基础避免 0） */
    @Column(name = "weight", nullable = false)
    private Integer weight = 50;

    /** 模型名映射 JSONB：{"gpt-4o-mini":"deepseek-chat", ...} */
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "model_mapping", columnDefinition = "jsonb")
    private Map<String, String> modelMapping;

    /**
     * 扩展配置 JSONB：
     * - Doubao 搜索：{"ak":"xxx","sk":"xxx"}
     * - 其他自定义参数
     */
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "extra_config", columnDefinition = "jsonb")
    private Map<String, Object> extraConfig;

    @Column(name = "timeout_ms", nullable = false)
    private Integer timeoutMs = 30000;

    @Column(name = "max_retries", nullable = false)
    private Integer maxRetries = 2;

    /** Key 策略：RANDOM/POLLING */
    @Column(name = "key_strategy", nullable = false, length = 16)
    private String keyStrategy = "POLLING";

    /** 自动禁用：连续失败触发 ChannelBanService */
    @Column(name = "auto_ban", nullable = false)
    private Boolean autoBan = true;

    /** 状态：ENABLED/DISABLED_MANUAL/DISABLED_AUTO */
    @Column(name = "status", nullable = false, length = 16)
    private String status = "ENABLED";

    /** 亲和性 TTL（秒） */
    @Column(name = "affinity_ttl", nullable = false)
    private Integer affinityTtl = 1800;

    @Column(name = "created_by")
    private UUID createdBy;

    @Column(name = "updated_by")
    private UUID updatedBy;

    @Column(name = "created_at", nullable = false)
    private OffsetDateTime createdAt = OffsetDateTime.now();

    @Column(name = "updated_at", nullable = false)
    private OffsetDateTime updatedAt = OffsetDateTime.now();

    @PreUpdate
    public void preUpdate() {
        this.updatedAt = OffsetDateTime.now();
    }
}
