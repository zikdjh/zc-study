package com.back.search.application;

import com.back.shared.enums.ResourceTypeEnum;
import com.back.shared.enums.SearchRoutingStrategyEnum;
import com.back.shared.enums.ServiceStatusEnum;
import com.back.shared.util.ChannelSelector;
import com.back.search.infrastructure.provider.SearchProviderFactory;
import com.back.search.domain.port.SearchConfigService;
import com.back.search.domain.port.SearchProvider;
import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchGlobalSettings;
import com.back.search.domain.model.SearchRequest;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.*;

/**
 * 搜索路由器
 *
 * <p>职责：
 *   1. 根据 SearchRequest + 全局路由策略，选出本次搜索使用的引擎
 *   2. 根据资源类型做偏好路由（doc/mindmap→Doubao, quiz/reading→Doubao/Tavily, code→Doubao）
 *   3. 兼容 AGENT_DIRECTED 模式下的 overrideEngine
 *   4. 支持多级降级：P0 失败 → P1 → P2
 *
 * <p>注意：本类只负责"选引擎"，不负责"调 API"，调用由 {@link SearchFacade} 执行
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class SearchRouter {

    private final SearchConfigService searchConfigService;
    private final SearchProviderFactory providerFactory;
    private final ChannelSelector channelSelector;

    /**
     * 路由：选出单个主引擎（用于非交叉验证场景）
     *
     * @return 选中的引擎配置 + Provider；无可用返回 Optional.empty()
     */
    public Optional<RoutedEngine> routeOne(SearchRequest request) {
        SearchGlobalSettings gs = searchConfigService.getGlobalSettings();
        SearchRoutingStrategyEnum strategy = SearchRoutingStrategyEnum.fromCode(gs.getRoutingStrategy());
        List<SearchEngineConfig> allEnabled = filterRoutable(searchConfigService.getEnabledEngines());
        if (allEnabled.isEmpty()) {
            log.warn("[SearchRouter] 没有启用的搜索引擎可用");
            return Optional.empty();
        }

        SearchEngineConfig picked;
        switch (strategy) {
            case PRIMARY_ONLY -> {
                picked = pickByPrimary(allEnabled, gs.getPrimaryEngine(), null);
            }
            case ROUND_ROBIN, WEIGHTED -> {
                // 直接用 ChannelSelector（按优先级分层 + 同层加权）
                picked = channelSelector.selectOne(allEnabled, null);
            }
            case AGENT_DIRECTED -> {
                // 先尊重 overrideEngine
                String override = request.normalizedOverrideEngine();
                if (override != null) {
                    picked = pickByPrimary(allEnabled, override, null);
                    if (picked == null) {
                        log.warn("[SearchRouter] Agent 指定的引擎 {} 未启用/不存在，回退主引擎", override);
                    } else {
                        return toRouted(picked);
                    }
                }
                // 否则：资源类型偏好 + 主引擎兜底
                ResourceTypeEnum rt = request.resourceTypeEnum();
                picked = pickByResourcePreference(allEnabled, rt, gs.getPrimaryEngine());
            }
            default -> {
                picked = channelSelector.selectOne(allEnabled, gs.getPrimaryEngine());
            }
        }

        if (picked == null) {
            picked = allEnabled.get(0);
        }
        return toRouted(picked);
    }

    /**
     * 路由：选出交叉验证所需的引擎列表（≥2个用于交叉验证）
     *
     * @return 可参与交叉验证的路由结果列表（按优先级排序）
     */
    public List<RoutedEngine> routeForCrossValidate(SearchRequest request, int atLeast) {
        List<SearchEngineConfig> allEnabled = filterRoutable(searchConfigService.getEnabledEngines());
        if (allEnabled.isEmpty()) return Collections.emptyList();

        // 先按优先级 P0→P1→P2，同层按权重降序
        List<SearchEngineConfig> sorted = new ArrayList<>(allEnabled);
        sorted.sort((a, b) -> {
            int pa = priorityOrd(a.getPriority());
            int pb = priorityOrd(b.getPriority());
            if (pa != pb) return Integer.compare(pa, pb);
            int wa = a.getWeight() == null ? 0 : a.getWeight();
            int wb = b.getWeight() == null ? 0 : b.getWeight();
            return Integer.compare(wb, wa); // 降序
        });

        // 资源类型偏好引擎提前
        ResourceTypeEnum rt = request.resourceTypeEnum();
        List<SearchEngineConfig> result = new ArrayList<>();
        for (SearchEngineConfig e : sorted) {
            if (rt.isEnginePreferred(e.getEngineCode())) {
                result.add(e);
            }
        }
        for (SearchEngineConfig e : sorted) {
            if (!result.contains(e)) result.add(e);
        }

        // 截取至少 atLeast 个，或取所有
        int limit = Math.max(atLeast, Math.min(result.size(), 3)); // 默认最多 3 个引擎做交叉
        List<RoutedEngine> out = new ArrayList<>();
        for (int i = 0; i < Math.min(limit, result.size()); i++) {
            Optional<RoutedEngine> re = toRouted(result.get(i));
            re.ifPresent(out::add);
        }
        return out;
    }

    /**
     * 故障转移：获取下一层级的降级引擎（用于调用失败后切换）
     *
     * @param failedEngineCode 失败的引擎编码
     * @return 同或下一层的另一个引擎，或 null
     */
    public Optional<RoutedEngine> failover(String failedEngineCode, SearchRequest request) {
        List<SearchEngineConfig> allEnabled = filterRoutable(searchConfigService.getEnabledEngines());
        if (allEnabled.isEmpty()) return Optional.empty();
        SearchEngineConfig failed = null;
        for (SearchEngineConfig e : allEnabled) {
            if (failedEngineCode.equalsIgnoreCase(e.getEngineCode())) {
                failed = e;
                break;
            }
        }
        List<SearchEngineConfig> candidates = new ArrayList<>();
        if (failed == null) {
            candidates.addAll(allEnabled);
        } else {
            int failedOrd = priorityOrd(failed.getPriority());
            for (SearchEngineConfig e : allEnabled) {
                if (failedEngineCode.equalsIgnoreCase(e.getEngineCode())) continue;
                int o = priorityOrd(e.getPriority());
                if (o >= failedOrd) candidates.add(e); // 同级或降级
            }
            // 如果候选为空，允许上层
            if (candidates.isEmpty()) {
                for (SearchEngineConfig e : allEnabled) {
                    if (failedEngineCode.equalsIgnoreCase(e.getEngineCode())) continue;
                    candidates.add(e);
                }
            }
        }
        if (candidates.isEmpty()) return Optional.empty();
        SearchEngineConfig picked = channelSelector.selectOne(candidates, null);
        return toRouted(picked);
    }

    // ============================================================
    // 内部工具
    // ============================================================

    private Optional<RoutedEngine> toRouted(SearchEngineConfig cfg) {
        if (cfg == null) return Optional.empty();
        SearchProvider p = providerFactory.find(cfg.getEngineCode());
        if (p == null) {
            log.warn("[SearchRouter] 引擎 {} 无对应 Provider（未注册），跳过", cfg.getEngineCode());
            return Optional.empty();
        }
        return Optional.of(new RoutedEngine(cfg, p));
    }

    /** 过滤掉 Provider 未注册的引擎（避免拿到配置但调用不了） */
    private List<SearchEngineConfig> filterRoutable(List<SearchEngineConfig> engines) {
        List<SearchEngineConfig> out = new ArrayList<>();
        for (SearchEngineConfig e : engines) {
            if (e.getEnabled() == null || !e.getEnabled()) continue;
            if (!ServiceStatusEnum.ENABLED.getCode().equalsIgnoreCase(
                    e.getPriority())) { /* priority 字段不是 status，跳过 */ }
            if (providerFactory.hasProvider(e.getEngineCode())) {
                out.add(e);
            }
        }
        return out;
    }

    private SearchEngineConfig pickByPrimary(List<SearchEngineConfig> engines, String primary, String fallback) {
        if (primary != null && !primary.isBlank()) {
            for (SearchEngineConfig e : engines) {
                if (primary.equalsIgnoreCase(e.getEngineCode())) return e;
            }
        }
        if (fallback != null && !fallback.isBlank()) {
            for (SearchEngineConfig e : engines) {
                if (fallback.equalsIgnoreCase(e.getEngineCode())) return e;
            }
        }
        return null;
    }

    /**
     * 资源类型偏好选择：
     * - 优先选择该资源类型推荐且优先级最高的引擎
     * - 如果主引擎是推荐引擎则优先主引擎
     * - 否则按 P0→P1→P2 取第一个推荐引擎；没有推荐引擎则返回主引擎
     */
    private SearchEngineConfig pickByResourcePreference(List<SearchEngineConfig> engines,
                                                        ResourceTypeEnum rt,
                                                        String primaryEngine) {
        // 主引擎如果是推荐引擎，直接选主引擎
        if (primaryEngine != null) {
            SearchEngineConfig primary = pickByPrimary(engines, primaryEngine, null);
            if (primary != null && rt.isEnginePreferred(primary.getEngineCode())) {
                return primary;
            }
        }

        // 分优先级找第一个推荐引擎
        String[] tiers = {"P0", "P1", "P2"};
        for (String tier : tiers) {
            for (SearchEngineConfig e : engines) {
                if (tier.equalsIgnoreCase(e.getPriority())
                        && rt.isEnginePreferred(e.getEngineCode())) {
                    return e;
                }
            }
        }

        // 没有推荐引擎，回退主引擎
        return pickByPrimary(engines, primaryEngine, null);
    }

    private static int priorityOrd(String p) {
        if (p == null) return 99;
        return switch (p.toUpperCase(Locale.ROOT)) {
            case "P0" -> 0;
            case "P1" -> 1;
            case "P2" -> 2;
            default -> 99;
        };
    }

    /**
     * 路由结果（配置 + Provider 绑定）
     */
    public record RoutedEngine(SearchEngineConfig config, SearchProvider provider) {
        public String engineCode() {
            return config.getEngineCode();
        }
    }
}
