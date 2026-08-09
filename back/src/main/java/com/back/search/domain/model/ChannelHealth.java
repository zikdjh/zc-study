package com.back.search.domain.model;

import jakarta.persistence.*;
import lombok.Data;

import java.time.OffsetDateTime;

/**
 * 渠道健康检测历史表（T-18）
 * 独立表避免 model_service 主表膨胀（项目硬约束）
 */
@Data
@Entity
@Table(name = "t_channel_health", indexes = {
        @Index(name = "idx_ch_service_id", columnList = "serviceId"),
        @Index(name = "idx_ch_checked_at", columnList = "checkedAt"),
        @Index(name = "idx_ch_result", columnList = "checkResult")
})
public class ChannelHealth {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /** 关联渠道 ID（t_model_service.id），不加外键避免跨分组耦合 */
    @Column(name = "service_id", nullable = false)
    private Long serviceId;

    /** 关联渠道编码（冗余，便于查询） */
    @Column(name = "service_code", nullable = false, length = 64)
    private String serviceCode;

    /** 检测类型：SCHEDULED(定时) / MANUAL(手动) / BATCH(批量任务) */
    @Column(name = "check_type", nullable = false, length = 16)
    private String checkType;

    /** 检测结果：SUCCESS / FAIL_AUTH / FAIL_TIMEOUT / FAIL_QUOTA / FAIL_PROTOCOL / FAIL_NETWORK / FAIL_UNKNOWN */
    @Column(name = "check_result", nullable = false, length = 24)
    private String checkResult;

    /** 耗时毫秒 */
    @Column(name = "latency_ms")
    private Long latencyMs;

    /** HTTP 状态码（如可得） */
    @Column(name = "http_status")
    private Integer httpStatus;

    /** 错误或响应摘要（截断 500 字符） */
    @Column(name = "message", length = 500)
    private String message;

    /** 使用的 Key ID（-1 表示无 Key） */
    @Column(name = "used_key_id")
    private Long usedKeyId;

    /** 检测时间 */
    @Column(name = "checked_at", nullable = false)
    private OffsetDateTime checkedAt = OffsetDateTime.now();
}
