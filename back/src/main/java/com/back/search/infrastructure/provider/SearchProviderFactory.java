package com.back.search.infrastructure.provider;

import com.back.shared.exception.ConfigException;
import com.back.search.domain.port.SearchProvider;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Search Provider 工厂
 *
 * <p>利用 Spring 自动注入所有 {@link SearchProvider} 实现，按 engineCode 查表
 * <p>开闭原则：新增引擎只需实现 SearchProvider + @Component，无需修改本类
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class SearchProviderFactory {

    private final List<SearchProvider> providers;

    /**
     * 根据引擎编码获取 Provider
     *
     * @param engineCode ANYSEARCH/DOUBAO/TAVILY（大小写不敏感）
     * @return 匹配的 Provider
     * @throws ConfigException 未找到时抛出（含 UNSUPPORTED_ENGINE code）
     */
    public SearchProvider require(String engineCode) {
        String up = normalize(engineCode);
        for (SearchProvider p : providers) {
            if (p.supports(up)) return p;
        }
        throw new ConfigException("UNSUPPORTED_ENGINE", "未注册的搜索引擎编码：" + engineCode
                + "，已注册：" + registeredCodes());
    }

    /**
     * 安全获取，找不到返回 null
     */
    public SearchProvider find(String engineCode) {
        String up = normalize(engineCode);
        for (SearchProvider p : providers) {
            if (p.supports(up)) return p;
        }
        return null;
    }

    /** 判断是否注册了某引擎 Provider */
    public boolean hasProvider(String engineCode) {
        return find(engineCode) != null;
    }

    /** 返回所有已注册引擎编码列表（用于日志/调试） */
    public java.util.List<String> registeredCodes() {
        java.util.List<String> codes = new java.util.ArrayList<>();
        for (SearchProvider p : providers) {
            // 通过 supports 反推？但默认实现只有一个 code，利用类约定推断
            if (p instanceof AbstractSearchProvider asp) {
                codes.add(asp.defaultEngineCode());
            } else {
                codes.add(p.getProviderName());
            }
        }
        return codes;
    }

    /** 返回 engineCode → Provider 的快照 Map（用于批量处理） */
    public Map<String, SearchProvider> asMap() {
        Map<String, SearchProvider> m = new HashMap<>();
        for (SearchProvider p : providers) {
            if (p instanceof AbstractSearchProvider asp) {
                m.put(asp.defaultEngineCode(), p);
            }
        }
        return m;
    }

    private static String normalize(String code) {
        if (code == null) return "";
        return code.trim().toUpperCase(Locale.ROOT);
    }
}
