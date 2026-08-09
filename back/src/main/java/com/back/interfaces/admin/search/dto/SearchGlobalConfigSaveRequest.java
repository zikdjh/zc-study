package com.back.interfaces.admin.search.dto;

import lombok.Data;

/**
 * 搜索全局配置保存请求 DTO
 */
@Data
public class SearchGlobalConfigSaveRequest {

    /** AGENT_DIRECTED / PRIMARY_ONLY / ROUND_ROBIN / WEIGHTED */
    private String routingStrategy;

    /** 主引擎编码：ANYSEARCH / DOUBAO / TAVILY */
    private String primaryEngine;

    private Boolean crossValidateEnabled;

    /** 最少同意引擎数（≥2 防幻觉） */
    private Integer crossValidateMinAgree;

    /** 余弦相似度阈值 */
    private Double crossValidateCosineThr;
}
