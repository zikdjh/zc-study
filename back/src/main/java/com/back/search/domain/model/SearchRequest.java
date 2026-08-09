package com.back.search.domain.model;

import com.back.shared.enums.ResourceTypeEnum;
import com.back.shared.enums.SearchTagEnum;
import lombok.Builder;
import lombok.Data;

import java.util.Locale;
import java.util.Map;

/**
 * 搜索采购请求 DTO
 * 业务层统一使用该对象调用搜索网关，与具体搜索引擎解耦
 */
@Data
@Builder(toBuilder = true)
public class SearchRequest {

    /** 搜索关键词/查询语句（必填） */
    private String query;

    /**
     * 资源类型（doc/mindmap/quiz/reading/code）
     * 影响：
     *  - 路由策略：选推荐引擎
     *  - 结果格式：适配器按资源类型提取对应内容
     */
    @Builder.Default
    private String resourceType = "doc";

    /** 搜索标签（general/academic/news 等），null 表示不指定，由网关自动路由 */
    private String tag;

    /** 返回结果条数上限（默认 10） */
    @Builder.Default
    private Integer topK = 10;

    /** 搜索语言：zh/en/auto（默认 auto） */
    @Builder.Default
    private String language = "auto";

    /**
     * 强制指定引擎编码（覆盖路由策略）
     * 仅 AGENT_DIRECTED 策略下显式指定时生效
     * 如：ANYSEARCH / DOUBAO / TAVILY
     */
    private String overrideEngine;

    /** 是否触发交叉验证（null 时使用全局配置 crossValidateEnabled） */
    private Boolean forceCrossValidate;

    /** 会话 ID（用于亲和性缓存，可选） */
    private String sessionId;

    /** 用户 ID（用于亲和性缓存，可选） */
    private String userId;

    /** 时间范围：day/week/month/year 或自定义（各 Provider 自行解析） */
    private String timeRange;

    /** 扩展参数透传：search_depth、topic、freshness 等引擎专用参数 */
    private Map<String, Object> extra;

    // ---------- 便捷方法 ----------

    public ResourceTypeEnum resourceTypeEnum() {
        return ResourceTypeEnum.fromCode(resourceType);
    }

    public SearchTagEnum tagEnum() {
        return SearchTagEnum.fromCode(tag);
    }

    public String getTagEnumCode() {
        return tag;
    }

    public String normalizedOverrideEngine() {
        if (overrideEngine == null || overrideEngine.isBlank()) return null;
        return overrideEngine.trim().toUpperCase(Locale.ROOT);
    }
}
