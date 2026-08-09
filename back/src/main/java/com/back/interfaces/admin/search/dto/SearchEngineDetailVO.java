package com.back.interfaces.admin.search.dto;

import com.back.shared.util.DesensitizeUtil;
import lombok.Data;

import java.time.OffsetDateTime;
import java.util.Map;

/**
 * 搜索引擎渠道详情响应 DTO（脱敏）
 */
@Data
public class SearchEngineDetailVO {

    private Long id;

    private String serviceCode;

    private String serviceName;

    private String protocol;

    private String baseUrl;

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

    /** Doubao AK 脱敏值 */
    private String akMasked;

    /** Doubao SK 脱敏值 */
    private String skMasked;

    private Map<String, Object> extraConfig;

    /** 最近一次健康检测结果 */
    private String lastHealthResult;

    private OffsetDateTime lastHealthAt;

    /** 连续失败计数 */
    private Integer failCount;

    private OffsetDateTime createdAt;

    private OffsetDateTime updatedAt;

    /**
     * 从 DB ak/sk 设置脱敏值
     */
    public void setAkRaw(String ak) {
        this.akMasked = DesensitizeUtil.maskKey(ak);
    }

    public void setSkRaw(String sk) {
        this.skMasked = DesensitizeUtil.maskKey(sk);
    }
}
