package com.back.interfaces.admin.search.dto;

import lombok.Data;

import java.time.OffsetDateTime;

/**
 * 搜索引擎渠道详情响应 DTO（脱敏）
 */
@Data
public class SearchEngineDetailVO {

    private Long id;

    private String serviceCode;

    private String serviceName;

    private String protocol;

    private String serviceGroup;

    private String priority;

    private Integer weight;

    private Integer timeoutMs;

    private Integer maxRetries;

    private String keyStrategy;

    private Boolean autoBan;

    private String status;

    private Integer affinityTtl;

    /** API Key 数量 */
    private Integer keyCount;

    /** 启用的 Key 数量 */
    private Integer enabledKeyCount;

    /** 最近一次健康检测结果 */
    private String lastHealthResult;

    private OffsetDateTime lastHealthAt;

    /** 连续失败计数 */
    private Integer failCount;

    private OffsetDateTime createdAt;

    private OffsetDateTime updatedAt;

}
