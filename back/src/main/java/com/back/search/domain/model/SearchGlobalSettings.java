package com.back.search.domain.model;

import lombok.Data;

/**
 * 搜索全局配置 DTO
 * 替代 SearchProperties 顶层字段
 */
@Data
public class SearchGlobalSettings {

    /** 路由策略：AGENT_DIRECTED / PRIMARY_ONLY / ROUND_ROBIN / WEIGHTED */
    private String routingStrategy;

    /**
     * 主引擎编码（大写）：ANYSEARCH / DOUBAO / TAVILY
     * 当 routingStrategy = AGENT_DIRECTED 时，只有主引擎自动路由，其他需显式覆盖
     */
    private String primaryEngine;

    /** 交叉验证开关 */
    private Boolean crossValidateEnabled;

    /** 便于条件判断的布尔访问器；空值按关闭处理。 */
    public boolean isCrossValidateEnabled() {
        return Boolean.TRUE.equals(crossValidateEnabled);
    }

    /** 交叉验证：最少同意引擎数（防幻觉：≥2） */
    private Integer crossValidateMinAgreeCount;

    /** 交叉验证：余弦相似度阈值 */
    private Double crossValidateCosineThreshold;
}
