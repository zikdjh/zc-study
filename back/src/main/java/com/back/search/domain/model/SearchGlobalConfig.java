package com.back.search.domain.model;

import jakarta.persistence.*;
import lombok.Data;

import java.time.OffsetDateTime;
import java.util.UUID;

/**
 * 搜索全局配置表（单例表，仅 1 行记录 id=1）
 * 替代原 SearchProperties 中：
 *   - routingStrategy
 *   - primaryEngine
 *   - crossValidate.enabled/minAgreeCount/cosineThreshold
 */
@Data
@Entity
@Table(name = "t_search_global_config")
public class SearchGlobalConfig {

    /** 单例表固定 id=1 */
    public static final Long SINGLETON_ID = 1L;

    @Id
    private Long id;

    /** 路由策略：AGENT_DIRECTED / PRIMARY_ONLY / ROUND_ROBIN / WEIGHTED */
    @Column(name = "routing_strategy", nullable = false, length = 32)
    private String routingStrategy = "AGENT_DIRECTED";

    /** 主引擎：对应 t_model_service.service_code（如 anysearch-default） */
    @Column(name = "primary_engine", nullable = false, length = 32)
    private String primaryEngine = "ANYSEARCH";

    /** 交叉验证开关（防幻觉硬约束：至少 2 引擎一致才采信） */
    @Column(name = "cross_validate_enabled", nullable = false)
    private Boolean crossValidateEnabled = true;

    /** 交叉验证：最少同意引擎数 */
    @Column(name = "cross_validate_min_agree", nullable = false)
    private Integer crossValidateMinAgree = 2;

    /** 交叉验证：余弦相似度阈值 */
    @Column(name = "cross_validate_cosine_thr", nullable = false)
    private Double crossValidateCosineThr = 0.92;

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
