package com.back.search.domain.port;

import com.back.search.domain.model.SearchRequest;
import com.back.search.domain.model.SearchResponse;

/**
 * 搜索供应商（Search Provider）SPI 接口
 *
 * <p>每个搜索引擎（AnySearch/Doubao/Tavily）实现一个本接口
 * <p>新搜索引擎接入步骤：
 *   1. 新增 XXXSearchProvider 继承 {@link com.back.search.infrastructure.provider.AbstractSearchProvider}
 *   2. 实现 {@link #supports(String)} 返回对应 engineCode
 *   3. 实现 {@link #doSearch(SearchRequest, com.back.search.domain.model.SearchEngineConfig)} 完成协议适配
 *   4. 使用 {@code @Component} 注册为 Spring Bean（工厂会自动发现）
 *
 * <p>架构：SearchFacade → SearchProviderFactory → 具体 Provider → 上游 API
 */
public interface SearchProvider {

    /**
     * 该 Provider 是否支持指定引擎编码
     *
     * @param engineCode 引擎编码（大写：ANYSEARCH/DOUBAO/TAVILY 等）
     * @return true 表示本 Provider 可以处理该引擎
     */
    boolean supports(String engineCode);

    /**
     * 执行搜索
     *
     * @param request 归一化搜索请求（业务层传入）
     * @param config  当前引擎配置（含固定 baseUrl、当前 API Key 和 timeout 等）
     * @return 归一化搜索响应
     */
    SearchResponse search(SearchRequest request, com.back.search.domain.model.SearchEngineConfig config);

    /**
     * 连通性/配额健康检查
     * 使用最小请求量（num=1，query="test"）避免消耗配额
     *
     * @param config 引擎配置
     * @return true=通过，false=失败（失败原因写入 ChannelBanService）
     */
    default boolean healthCheck(com.back.search.domain.model.SearchEngineConfig config) {
        try {
            SearchRequest ping = SearchRequest.builder()
                    .query("test")
                    .resourceType("doc")
                    .topK(1)
                    .language("auto")
                    .build();
            SearchResponse resp = search(ping, config);
            return resp.getSuccess() != null && resp.getSuccess();
        } catch (Exception ex) {
            return false;
        }
    }

    /**
     * 返回该 Provider 支持的引擎编码（用于日志/调试）
     */
    default String getProviderName() {
        return this.getClass().getSimpleName();
    }
}
