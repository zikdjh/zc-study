package com.back.search.domain.model;

import lombok.Builder;
import lombok.Data;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

/**
 * 搜索采购响应 DTO
 * 业务层统一使用该对象接收结果
 */
@Data
@Builder
public class SearchResponse {

    /** 原始搜索请求（原样回传） */
    private SearchRequest request;

    /** 实际命中的搜索引擎编码（可能与请求 overrideEngine 不同，如降级） */
    private String engineCode;

    /** 实际使用的上游 API（调试用） */
    private String upstreamEndpoint;

    /** 是否成功 */
    @Builder.Default
    private Boolean success = false;

    /** 错误码（success=false 时填写）：AUTH/TIMEOUT/QUOTA/UPSTREAM/UNKNOWN */
    private String errorCode;

    /** 错误信息（success=false 时填写） */
    private String errorMessage;

    /** 结果列表 */
    @Builder.Default
    private List<SearchResultItem> items = new ArrayList<>();

    /** 结果总数（引擎提供的估算值，无则 null） */
    private Long totalCount;

    /** 响应耗时（毫秒，从请求发到收到响应） */
    private Long latencyMs;

    /** 响应时间戳 */
    @Builder.Default
    private Instant respondedAt = Instant.now();

    /** 是否来自交叉验证聚合（true 表示 items 是多引擎 merge 结果） */
    @Builder.Default
    private Boolean crossValidated = false;

    /** 交叉验证：参与的引擎编码列表 */
    private List<String> crossEngines;

    // ---------- 便捷工厂 ----------

    public static SearchResponse fail(SearchRequest req, String engineCode, String errorCode, String errorMessage) {
        return SearchResponse.builder()
                .request(req)
                .engineCode(engineCode)
                .success(false)
                .errorCode(errorCode)
                .errorMessage(errorMessage)
                .respondedAt(Instant.now())
                .build();
    }

    public static SearchResponse fail(SearchRequest req, String engineCode, String errorCode, String errorMessage, long latencyMs) {
        return SearchResponse.builder()
                .request(req)
                .engineCode(engineCode)
                .success(false)
                .errorCode(errorCode)
                .errorMessage(errorMessage)
                .latencyMs(latencyMs)
                .respondedAt(Instant.now())
                .build();
    }

    public static SearchResponse ok(SearchRequest req, String engineCode, List<SearchResultItem> items) {
        return SearchResponse.builder()
                .request(req)
                .engineCode(engineCode)
                .success(true)
                .items(items == null ? new ArrayList<>() : items)
                .respondedAt(Instant.now())
                .build();
    }
}
