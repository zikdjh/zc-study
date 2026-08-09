package com.back.search.application;

import com.back.shared.enums.SearchRoutingStrategyEnum;
import com.back.search.domain.port.SearchConfigService;
import com.back.search.domain.port.SearchProvider;
import com.back.search.domain.model.*;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.*;

/**
 * 搜索门面（Search Facade）
 *
 * <p>业务层唯一调用入口：
 * <pre>
 *   SearchResponse resp = searchFacade.search(SearchRequest.builder()
 *       .query("Java 多线程")
 *       .resourceType("doc")   // doc/mindmap/quiz/reading/code
 *       .topK(10)
 *       .build());
 * </pre>
 *
 * <p>本类职责编排：
 *   1. 读取全局配置，判断是否需要交叉验证
 *   2. 通过 {@link SearchRouter} 路由选择引擎
 *   3. 调用 {@link SearchProvider} 执行搜索
 *   4. 单引擎失败 → L1 同层 failover → L2 跨优先级降级 → L3 最终返回
 *   5. 多引擎交叉验证 → {@link CrossValidationService} 聚合去重 & 同意度过滤
 *
 * <p>架构层次：
 *   <ul>
 *     <li>业务层（Agent / 学习路径 / 资源生成）</li>
 *     <li>↓ 调用 SearchFacade.search()</li>
 *     <li>SearchFacade（门面，编排 + failover + 交叉验证）</li>
 *     <li>↓ 路由 / 配置</li>
 *     <li>SearchRouter + SearchConfigService（DB/yaml）</li>
 *     <li>↓ 选 Provider</li>
 *     <li>SearchProviderFactory → SearchProvider 接口</li>
 *     <li>↓ 各引擎适配</li>
     *     <li>AnySearchProvider / DoubaoSearchProvider / TavilySearchProvider</li>
 *     <li>↓ 采购</li>
 *     <li>各搜索引擎上游 API</li>
 *   </ul>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class SearchFacade {

    private final SearchConfigService searchConfigService;
    private final SearchRouter searchRouter;
    private final CrossValidationService crossValidationService;

    /**
     * 搜索：业务层统一入口
     *
     * @param request 搜索请求（必填 query）
     * @return 归一化搜索响应（永远非 null，失败时 success=false 带错误码）
     */
    public SearchResponse search(SearchRequest request) {
        if (request == null || request.getQuery() == null || request.getQuery().isBlank()) {
            return SearchResponse.fail(null, "N/A", "BAD_REQUEST", "query 不能为空");
        }
        Instant start = Instant.now();
        SearchGlobalSettings gs = searchConfigService.getGlobalSettings();
        SearchRoutingStrategyEnum strategy = SearchRoutingStrategyEnum.fromCode(gs.getRoutingStrategy());

        // 判断是否触发交叉验证：
        //   request.forceCrossValidate 为 true → 强制开
        //   为 false → 强制关
        //   为 null → 使用全局配置
        boolean doCross;
        if (request.getForceCrossValidate() != null) {
            doCross = request.getForceCrossValidate();
        } else {
            doCross = Boolean.TRUE.equals(gs.getCrossValidateEnabled());
        }

        SearchResponse result;
        if (doCross) {
            result = searchCrossValidated(request, gs);
        } else {
            result = searchSingleWithFailover(request, strategy, gs);
        }

        long total = Duration.between(start, Instant.now()).toMillis();
        if (log.isDebugEnabled() || total > 3000) {
            log.info("[SearchFacade] query={}, cross={}, success={}, engine={}, items={}, totalLatency={}ms",
                    truncate(request.getQuery()), doCross, result.getSuccess(),
                    result.getEngineCode(),
                    result.getItems() == null ? 0 : result.getItems().size(),
                    total);
        }
        return result;
    }

    // ============================================================
    // 单引擎 + 三级故障转移
    // ============================================================

    private SearchResponse searchSingleWithFailover(SearchRequest request,
                                                    SearchRoutingStrategyEnum strategy,
                                                    SearchGlobalSettings gs) {
        // L1：主路由
        Optional<SearchRouter.RoutedEngine> routed = searchRouter.routeOne(request);
        if (routed.isEmpty()) {
            return SearchResponse.fail(request, "N/A", "NO_ENGINE", "没有可用的搜索引擎配置");
        }
        SearchRouter.RoutedEngine current = routed.get();
        SearchResponse first = current.provider().search(request, current.config());
        if (first.getSuccess() != null && first.getSuccess()) return first;
        String firstEngine = current.engineCode();
        String firstErr = first.getErrorCode() + ":" + first.getErrorMessage();

        // 鉴权错误不重试（其他渠道大概率也不通，除非配置不同 key）
        if ("AUTH".equals(first.getErrorCode())) {
            log.warn("[SearchFacade-L1] 引擎{}鉴权失败，不做跨引擎重试：{}", firstEngine, firstErr);
        } else {
            // L2：failover 同层或下一层 1 次
            Optional<SearchRouter.RoutedEngine> l2 = searchRouter.failover(firstEngine, request);
            if (l2.isPresent() && !l2.get().engineCode().equalsIgnoreCase(firstEngine)) {
                SearchResponse r2 = l2.get().provider().search(request, l2.get().config());
                if (r2.getSuccess() != null && r2.getSuccess()) {
                    log.info("[SearchFacade-L2] 故障转移 {}→{} 成功", firstEngine, l2.get().engineCode());
                    return r2;
                }
            }
        }

        // L3：兜底遍历所有启用引擎，直到成功（限最多 2 次，防止过多调用）
        List<SearchRouter.RoutedEngine> all = searchRouter.routeForCrossValidate(request, 3);
        int tries = 0;
        for (SearchRouter.RoutedEngine e : all) {
            if (e.engineCode().equalsIgnoreCase(firstEngine)) continue;
            if (tries >= 2) break;
            tries++;
            try {
                SearchResponse r3 = e.provider().search(request, e.config());
                if (r3.getSuccess() != null && r3.getSuccess()) {
                    log.info("[SearchFacade-L3] 最终兜底 {} 成功", e.engineCode());
                    return r3;
                }
            } catch (Exception ex) {
                log.warn("[SearchFacade-L3] 兜底引擎 {} 抛错：{}", e.engineCode(), ex.getMessage());
            }
        }

        // 全部失败：返回第一次失败详情
        return first;
    }

    // ============================================================
    // 交叉验证：并行调用多个引擎 → merge
    // ============================================================

    private SearchResponse searchCrossValidated(SearchRequest request, SearchGlobalSettings gs) {
        int minAgree = gs.getCrossValidateMinAgreeCount() == null
                ? CrossValidationService.DEFAULT_MIN_AGREE
                : gs.getCrossValidateMinAgreeCount();
        Double thr = gs.getCrossValidateCosineThreshold();

        // 至少 minAgree 个引擎，最多 3 个（防成本过高）
        int targetEngines = Math.max(2, Math.min(3, Math.max(minAgree, 2)));
        List<SearchRouter.RoutedEngine> engines = searchRouter.routeForCrossValidate(request, targetEngines);

        if (engines.size() < minAgree) {
            // 启用引擎数不足，退化为单引擎搜索（不做交叉验证）
            log.warn("[SearchFacade] 启用引擎数 {} < minAgree {}，退化为单引擎搜索",
                    engines.size(), minAgree);
            return searchSingleWithFailover(request,
                    SearchRoutingStrategyEnum.fromCode(gs.getRoutingStrategy()),
                    gs);
        }

        // 并行调用（虚拟线程：Java 21+；降级为 ExecutorService 兼容）
        ExecutorService pool = Executors.newFixedThreadPool(Math.min(engines.size(), 3));
        try {
            List<Future<SearchResponse>> futures = new ArrayList<>();
            for (SearchRouter.RoutedEngine re : engines) {
                futures.add(pool.submit(() -> {
                    try {
                        return re.provider().search(request, re.config());
                    } catch (Exception ex) {
                        log.warn("[SearchFacade-Cross] 引擎 {} 调用抛错：{}", re.engineCode(), ex.getMessage());
                        return SearchResponse.fail(request, re.engineCode(), "UNKNOWN",
                                ex.getClass().getSimpleName() + ": " + ex.getMessage());
                    }
                }));
            }
            List<SearchResponse> responses = new ArrayList<>();
            for (Future<SearchResponse> f : futures) {
                try {
                    responses.add(f.get(60, TimeUnit.SECONDS));
                } catch (TimeoutException e) {
                    log.warn("[SearchFacade-Cross] 某引擎响应超时（>60s），不计入交叉");
                } catch (Exception e) {
                    log.warn("[SearchFacade-Cross] 获取结果异常：{}", e.getMessage());
                }
            }
            SearchResponse merged = crossValidationService.merge(request, responses, minAgree, thr);
            // 如果交叉过滤后结果为空（全部 agree 不足），退化为单引擎最高分结果
            if (merged.getItems() == null || merged.getItems().isEmpty()) {
                log.info("[SearchFacade-Cross] 交叉验证全部过滤为空，回退单引擎最佳结果");
                return responses.stream()
                        .filter(r -> r.getSuccess() != null && r.getSuccess())
                        .findFirst()
                        .orElse(responses.isEmpty() ? SearchResponse.fail(request, "N/A", "NO_RESULT", "所有引擎均无返回") : responses.get(0));
            }
            return merged;
        } finally {
            pool.shutdownNow();
        }
    }

    // ============================================================
    // 额外便捷方法
    // ============================================================

    /**
     * 便捷方法：只使用指定引擎（覆盖路由策略与交叉验证配置）
     * 用于 Agent 显式定向、健康检测 ping 等场景
     *
     * @param engineCode 引擎编码（ANYSEARCH/DOUBAO/TAVILY）
     */
    public SearchResponse searchDirect(String engineCode, SearchRequest request) {
        Optional<SearchEngineConfig> cfgOpt = searchConfigService.getEngineByCode(engineCode);
        if (cfgOpt.isEmpty()) {
            return SearchResponse.fail(request, engineCode, "NO_ENGINE", "引擎未配置/未启用：" + engineCode);
        }
        Optional<SearchRouter.RoutedEngine> routed = searchRouter.routeOne(
                request.toBuilder().overrideEngine(engineCode).build());
        if (routed.isEmpty()) {
            return SearchResponse.fail(request, engineCode, "NO_PROVIDER", "引擎 Provider 未注册：" + engineCode);
        }
        return routed.get().provider().search(request, routed.get().config());
    }

    private static String truncate(String s) {
        if (s == null) return "";
        return s.length() <= 24 ? s : s.substring(0, 24) + "...";
    }
}
