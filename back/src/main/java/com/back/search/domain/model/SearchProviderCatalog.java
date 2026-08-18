package com.back.search.domain.model;

import com.back.shared.constants.GatewayConstants;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Fixed, supported web-search provider catalog. Connection details are application-owned. */
public final class SearchProviderCatalog {

    private static final List<Definition> PROVIDERS = List.of(
            new Definition(GatewayConstants.ENGINE_ANYSEARCH, "AnySearch", "https://api.anysearch.com", "P0", 100),
            new Definition(GatewayConstants.ENGINE_TAVILY, "Tavily", "https://api.tavily.com", "P1", 90),
            new Definition(GatewayConstants.ENGINE_EXA, "Exa", "https://api.exa.ai", "P1", 80),
            new Definition(GatewayConstants.ENGINE_QUERIT, "Querit", "https://api.querit.ai", "P2", 70),
            new Definition(GatewayConstants.ENGINE_FIRECRAWL, "Firecrawl", "https://api.firecrawl.dev", "P2", 60),
            new Definition(GatewayConstants.ENGINE_DOUBAO, "豆包搜索", "https://open.feedcoopapi.com", "P1", 85),
            new Definition(GatewayConstants.ENGINE_SEARXNG, "本地 SearXNG", "http://localhost:8180", "P1", 75)
    );

    private static final Map<String, Definition> BY_CODE;

    static {
        Map<String, Definition> definitions = new LinkedHashMap<>();
        for (Definition provider : PROVIDERS) definitions.put(provider.code(), provider);
        BY_CODE = Map.copyOf(definitions);
    }

    private SearchProviderCatalog() { }

    public static List<Definition> all() {
        return PROVIDERS;
    }

    public static boolean supports(String code) {
        return definition(code) != null;
    }

    public static Definition require(String code) {
        Definition definition = definition(code);
        if (definition == null) throw new IllegalArgumentException("Unsupported search provider: " + code);
        return definition;
    }

    public static Definition definition(String code) {
        if (code == null || code.isBlank()) return null;
        return BY_CODE.get(code.trim().toUpperCase(Locale.ROOT));
    }

    public record Definition(String code, String displayName, String baseUrl, String priority, int weight) { }
}
