package com.back.interfaces.admin.search.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.Data;

import java.util.Map;

/**
 * 创建/更新 搜索引擎渠道 请求 DTO
 */
@Data
public class SearchEngineSaveRequest {

    /** 仅更新时传（创建时自动生成 UUID service_code） */
    private Long id;

    @NotBlank(message = "引擎编码不能为空")
    @Size(max = 64, message = "引擎编码最大64字符")
    private String serviceCode;

    @NotBlank(message = "显示名称不能为空")
    @Size(max = 128, message = "显示名称最大128字符")
    private String serviceName;

    /** ANYSEARCH / DOUBAO / TAVILY */
    @NotBlank(message = "协议类型不能为空")
    private String protocol;

    @NotBlank(message = "Base URL不能为空")
    @Size(max = 512)
    private String baseUrl;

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

    /** Doubao 搜索专用 AK */
    private String ak;

    /** Doubao 搜索专用 SK */
    private String sk;

    /** 其他扩展配置 JSON */
    private Map<String, Object> extraConfig;
}
