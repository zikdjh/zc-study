package com.back.search.domain.model;

import lombok.Builder;
import lombok.Data;

/**
 * 搜索结果条目 DTO
 * 所有搜索引擎返回结果统一归一化为该结构
 */
@Data
@Builder
public class SearchResultItem {

    /** 序号（从 1 开始） */
    private Integer rank;

    /** 标题 */
    private String title;

    /** 摘要/正文片段 */
    private String snippet;

    /** 原文 URL */
    private String url;

    /** 来源网站名/域名 */
    private String source;

    /** 来源网站 favicon URL（无则 null） */
    private String sourceIcon;

    /** 发布时间（ISO-8601，无则 null） */
    private String publishedAt;

    /** 作者（无则 null） */
    private String author;

    /**
     * 内容类型标识：
     *  - article/faq/news/code/tutorial/paper/video/doc
     *  由适配器根据 URL / snippet 启发式判定
     */
    private String contentType;

    /** 内容语言：zh/en（启发式判定） */
    private String lang;

    /** 评分/置信度（0-100，归一化，不同引擎可比） */
    private Double score;

    /** 原始引擎编码：ANYSEARCH/DOUBAO/TAVILY（用于交叉验证溯源） */
    private String engineCode;

    /** 原始 ID（去重用，引擎内部 id 或 URL 哈希） */
    private String rawId;

    /** 全文内容（引擎提供了全文时填充，如 Tavily 的 raw_content，无则 null） */
    private String fullContent;

    // ---------- 衍生字段（交叉验证阶段填充）----------

    /** 交叉验证：与其他引擎结果的相似度得分（0-1） */
    private Double crossSimilarity;

    /** 交叉验证：支持/同意该结果的引擎数 */
    private Integer agreeEngineCount;
}
