package com.back.search.infrastructure.provider;

import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchRequest;
import com.back.search.domain.model.SearchResultItem;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Local SearXNG JSON search adapter. It intentionally requires no API key. */
@Component
public class SearxngSearchProvider extends AbstractSearchProvider {

    @Override
    protected String defaultEngineCode() {
        return "SEARXNG";
    }

    @Override
    protected String buildUrl(SearchRequest request, SearchEngineConfig config) {
        StringBuilder url = new StringBuilder(normalizeBaseUrl(config.getBaseUrl()))
                .append("/search?q=")
                .append(encode(request.getQuery()))
                .append("&format=json&categories=general");
        String language = request.getLanguage();
        if (language != null && !language.isBlank() && !"auto".equalsIgnoreCase(language)) {
            url.append("&language=").append(encode(language));
        }
        return url.toString();
    }

    @Override
    protected HttpHeaders buildHeaders(SearchEngineConfig config) {
        HttpHeaders headers = new HttpHeaders();
        headers.setAccept(List.of(MediaType.APPLICATION_JSON));
        headers.set(HttpHeaders.USER_AGENT, "agent-search/1.0");
        return headers;
    }

    @Override
    protected Object buildBody(SearchRequest request) {
        return null;
    }

    @Override
    protected List<SearchResultItem> extractItems(String rawBody, SearchRequest request) {
        Map<String, Object> root = parseObj(rawBody);
        Object rawResults = root.get("results");
        if (!(rawResults instanceof List<?> results)) return Collections.emptyList();

        List<SearchResultItem> items = new ArrayList<>(results.size());
        int rank = 1;
        for (Object value : results) {
            if (!(value instanceof Map<?, ?> rawItem)) continue;
            Map<String, Object> item = new LinkedHashMap<>();
            rawItem.forEach((key, itemValue) -> item.put(String.valueOf(key), itemValue));

            String title = text(item, "title");
            String url = text(item, "url", "link");
            String content = text(item, "content", "snippet");
            String source = text(item, "engine", "source");
            String publishedAt = text(item, "publishedDate", "published_date", "date");
            Double score = number(item.get("score"));

            items.add(SearchResultItem.builder()
                    .rank(rank++)
                    .title(title)
                    .url(url)
                    .snippet(content)
                    .fullContent(content)
                    .source(source)
                    .publishedAt(publishedAt)
                    .contentType(detectContentType(url, content))
                    .lang(detectLang(content))
                    .score(score)
                    .rawId(urlHash(url.isBlank() ? title + "|" + rank : url))
                    .build());
        }
        return items;
    }

    @Override
    protected Double normalizeEngineScore(Double rawScore) {
        if (rawScore == null) return 60.0;
        return rawScore <= 1.0
                ? Math.max(0.0, Math.min(100.0, rawScore * 100.0))
                : Math.max(0.0, Math.min(100.0, rawScore));
    }

    @Override
    protected Long extractTotal(String rawBody) {
        Map<String, Object> root = parseObj(rawBody);
        Object value = root.get("number_of_results");
        if (value instanceof Number number) return number.longValue();
        return null;
    }

    private static String encode(String value) {
        return URLEncoder.encode(value == null ? "" : value, StandardCharsets.UTF_8);
    }

    private static String text(Map<String, Object> item, String... keys) {
        for (String key : keys) {
            Object value = item.get(key);
            if (value != null && !String.valueOf(value).isBlank()) return String.valueOf(value);
        }
        return "";
    }

    private static Double number(Object value) {
        return value instanceof Number number ? number.doubleValue() : null;
    }
}
