package com.back.interfaces.admin.search.dto;

import lombok.Data;

/**
 * 创建/更新 搜索引擎渠道 请求 DTO
 */
@Data
public class SearchEngineSaveRequest {

    /** 固定供应商记录 ID。管理端不得创建任意供应商。 */
    private Long id;

    /** P0/P1/P2 */
    private String priority = "P1";

    /** 同层权重 0-1000 */
    private Integer weight = 50;

    private Integer timeoutMs = 30000;

    private Integer maxRetries = 2;

    /** RANDOM/POLLING */
    private String keyStrategy = "POLLING";

    private Boolean autoBan = true;

    /** ENABLED/DISABLED_MANUAL */
    private String status = "ENABLED";

    /** 亲和性 TTL（秒） */
    private Integer affinityTtl = 1800;

}
