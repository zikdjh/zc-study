package com.back.config.startup;

import com.back.search.domain.port.SearchConfigService;
import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchGlobalSettings;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.ApplicationContext;
import org.springframework.context.event.EventListener;
import org.springframework.core.env.Environment;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Optional;

/**
 * 搜索配置验证器：应用启动后打印搜索配置摘要，用于确认数据字典配置是否生效
 *
 * <p>输出内容：
 * <ul>
 *   <li>当前 Profile</li>
 *   <li>SearchConfigService 实现类</li>
 *   <li>全局配置：路由策略 / 主引擎 / 交叉验证参数</li>
 *   <li>启用的搜索引擎列表（按优先级+权重排序），Key 脱敏显示</li>
 * </ul>
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class SearchConfigMigrationVerifier {

    private final ApplicationContext applicationContext;
    private final SearchConfigService searchConfigService;
    private final Environment environment;

    @EventListener(ApplicationReadyEvent.class)
    public void onReady() {
        try {
            String[] profiles = environment.getActiveProfiles();
            String profile = profiles.length == 0 ? "(default)" : String.join(",", profiles);
            String implClass = searchConfigService.getClass().getSimpleName();

            StringBuilder sb = new StringBuilder();
            sb.append("\n============================================================\n");
            sb.append("  搜索配置验证（SearchConfigService 数据字典配置）\n");
            sb.append("============================================================\n");
            sb.append(String.format("  当前 Profile      : %s%n", profile));
            sb.append(String.format("  配置实现类        : %s  (%s)%n",
                    implClass, "✅ 读数据字典 DB"));

            SearchGlobalSettings gs = searchConfigService.getGlobalSettings();
            sb.append(String.format("  [全局] 路由策略   : %s%n", gs.getRoutingStrategy()));
            sb.append(String.format("  [全局] 主引擎     : %s%n", gs.getPrimaryEngine()));
            sb.append(String.format("  [全局] 交叉验证   : enabled=%s, minAgree=%s, cosineThr=%s%n",
                    gs.getCrossValidateEnabled(),
                    gs.getCrossValidateMinAgreeCount(),
                    gs.getCrossValidateCosineThreshold()));

            List<SearchEngineConfig> engines = searchConfigService.getEnabledEngines();
            sb.append(String.format("  [引擎] 已启用渠道数: %d%n", engines.size()));
            for (SearchEngineConfig e : engines) {
                sb.append(String.format("    - %-12s | %-3s | w=%3d | %s | key=%s | ak=%s%n",
                        e.getEngineCode(),
                        e.getPriority(),
                        e.getWeight() == null ? 0 : e.getWeight(),
                        maskUrl(e.getBaseUrl()),
                        maskKey(e.getApiKey()),
                        e.getAk() == null ? "-" : "ak=" + maskKey(e.getAk()) + "/sk=" + maskKey(e.getSk())));
            }

            Optional<SearchEngineConfig> primary = searchConfigService.getPrimaryEngine();
            sb.append(String.format("  [主引擎] 解析结果  : %s%n",
                    primary.map(p -> p.getEngineCode() + " (" + p.getDisplayName() + ")")
                            .orElse("⚠️ 未找到，请检查 primaryEngine 配置")));

            sb.append("============================================================\n");
            log.info(sb.toString());
        } catch (Exception ex) {
            log.warn("[搜索配置迁移验证] 启动期校验失败（不影响其他功能）：{}", ex.getMessage());
        }
    }

    private String maskUrl(String url) {
        if (url == null) return "(null)";
        if (url.length() <= 48) return url;
        return url.substring(0, 45) + "...";
    }

    private String maskKey(String key) {
        if (key == null || key.isEmpty()) return "(空)";
        if (key.startsWith("ENC:")) {
            return "ENC:***" + key.substring(Math.max(4, key.length() - 4));
        }
        if (key.length() <= 8) return "****";
        return key.substring(0, 2) + "****" + key.substring(key.length() - 4);
    }
}
