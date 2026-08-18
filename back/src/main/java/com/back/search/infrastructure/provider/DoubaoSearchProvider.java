package com.back.search.infrastructure.provider;

import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchRequest;
import com.back.search.domain.model.SearchResultItem;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

import java.util.*;

/** Doubao web search using the single API-key contract. */
@Component
public class DoubaoSearchProvider extends AbstractSearchProvider {
    @Override protected String defaultEngineCode() { return "DOUBAO"; }

    @Override
    protected String buildUrl(SearchRequest request, SearchEngineConfig config) {
        return normalizeBaseUrl(config.getBaseUrl()) + "/search_api/web_search";
    }

    @Override
    protected HttpHeaders buildHeaders(SearchEngineConfig config) {
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.setAccept(List.of(MediaType.APPLICATION_JSON));
        if (config.getApiKey() != null && !config.getApiKey().isBlank()) {
            headers.setBearerAuth(config.getApiKey().trim());
        }
        return headers;
    }

    @Override
    protected Object buildBody(SearchRequest request) {
        int count = request.getTopK() == null ? 10 : Math.max(1, Math.min(50, request.getTopK()));
        return new LinkedHashMap<>(Map.of(
                "Query", request.getQuery() == null ? "" : request.getQuery(),
                "SearchType", "web",
                "Count", count,
                "Filter", Map.of("NeedContent", true, "NeedUrl", true)));
    }

    @Override
    protected List<SearchResultItem> extractItems(String rawBody, SearchRequest request) {
        Map<String, Object> root = parseObj(rawBody);
        List<Map<String, Object>> values = firstList(root, "Result.Items", "Result.WebResults",
                "Result.WebPages", "data.results", "results", "items");
        List<SearchResultItem> out = new ArrayList<>();
        int rank = 1;
        for (Map<String, Object> item : values) {
            String title = firstText(item, "Title", "title", "name");
            String url = firstText(item, "Url", "url", "link");
            String content = firstText(item, "Content", "content", "Summary", "summary", "Snippet", "snippet");
            out.add(SearchResultItem.builder().rank(rank++).title(title).url(url).snippet(content)
                    .fullContent(content).source(firstText(item, "SiteName", "source", "Source"))
                    .publishedAt(firstText(item, "PublishTime", "publishedAt", "date"))
                    .score(number(item, "Score", "score")).rawId(urlHash(url)).build());
        }
        return out;
    }

    @Override protected Double normalizeEngineScore(Double score) {
        if (score == null) return 70.0;
        if (score <= 1) return score * 100;
        if (score <= 5) return score * 20;
        return Math.min(100, score);
    }

    private List<Map<String, Object>> firstList(Map<String, Object> root, String... paths) {
        for (String path : paths) {
            Object value = getNested(root, path, null);
            if (value instanceof List<?> list) {
                List<Map<String, Object>> out = new ArrayList<>();
                for (Object item : list) if (item instanceof Map<?, ?> map) {
                    Map<String, Object> copy = new LinkedHashMap<>();
                    map.forEach((k, v) -> copy.put(String.valueOf(k), v));
                    out.add(copy);
                }
                return out;
            }
        }
        return List.of();
    }
    private String firstText(Map<String, Object> item, String... keys) {
        for (String key : keys) { Object value = item.get(key); if (value != null && !String.valueOf(value).isBlank()) return String.valueOf(value); }
        return "";
    }
    private Double number(Map<String, Object> item, String... keys) {
        for (String key : keys) if (item.get(key) instanceof Number n) return n.doubleValue();
        return null;
    }
}
