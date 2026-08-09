package com.back.search.domain.model;

import jakarta.persistence.*;
import lombok.Data;

import java.time.OffsetDateTime;

/**
 * 多 Key 明细表（T-11）
 * API Key 统一走本表，AES-256-GCM 加密，密文带 ENC: 前缀
 * 搜索引擎 api_key 存本表；Doubao 的 ak/sk 放 ModelService.extraConfig
 */
@Data
@Entity
@Table(name = "t_model_key", indexes = {
        @Index(name = "idx_mk_service_id", columnList = "serviceId"),
        @Index(name = "idx_mk_status", columnList = "keyStatus")
})
public class ModelKey {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "service_id", nullable = false)
    private Long serviceId;

    /** Key 标签（供管理员识别） */
    @Column(name = "key_label", length = 64)
    private String keyLabel;

    /** AES-256-GCM 加密后的密文，前缀 ENC: */
    @Column(name = "api_key_cipher", nullable = false, columnDefinition = "TEXT")
    private String apiKeyCipher;

    /** ENABLED/DISABLED_MANUAL/DISABLED_AUTO/DISABLED_QUOTA */
    @Column(name = "key_status", nullable = false, length = 16)
    private String keyStatus = "ENABLED";

    @Column(name = "quota_used", nullable = false)
    private Long quotaUsed = 0L;

    @Column(name = "quota_limit")
    private Long quotaLimit;

    @Column(name = "last_used_at")
    private OffsetDateTime lastUsedAt;

    @Column(name = "last_fail_at")
    private OffsetDateTime lastFailAt;

    @Column(name = "fail_count", nullable = false)
    private Integer failCount = 0;

    @Column(name = "created_at", nullable = false)
    private OffsetDateTime createdAt = OffsetDateTime.now();

    @Column(name = "updated_at", nullable = false)
    private OffsetDateTime updatedAt = OffsetDateTime.now();

    @PreUpdate
    public void preUpdate() {
        this.updatedAt = OffsetDateTime.now();
    }
}
