package com.back.search.domain.model;

import lombok.Data;

import java.util.Map;

/**
 * 搜索引擎配置 DTO（业务层使用，与数据源无关）
 * 从 t_model_service + t_model_key 组装
 */
@Data
public class SearchEngineConfig {

    /** 引擎编码：对应 protocol ANYSEARCH/DOUBAO/TAVILY（大写） */
    private String engineCode;

    /** 显示名称 */
    private String displayName;

    /** 是否启用 */
    private Boolean enabled = true;

    /** 上游 Base URL */
    private String baseUrl;

    /** API Key（单 key 场景，或多 key 时通过 key 策略选择的当前 key） */
    private String apiKey;

    /**
     * 火山（豆包）搜索专用 AK（Access Key）
     * 其他引擎为 null
     */
    private String ak;

    /**
     * 火山（豆包）搜索专用 SK（Secret Key）
     * 其他引擎为 null
     */
    private String sk;

    /** 优先级：P0(主力)/P1(备用)/P2(兜底) */
    private String priority;

    /** 同层权重 */
    private Integer weight;

    /** 超时毫秒 */
    private Integer timeoutMs = 30000;

    /** 最大重试次数（不含首次，默认 2） */
    private Integer maxRetries = 2;

    /** 扩展配置（其他自定义参数） */
    private Map<String, Object> extra;
}
