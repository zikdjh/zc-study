package com.back.search.infrastructure.provider;

import com.back.shared.enums.SearchTagEnum;
import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchRequest;
import com.back.search.domain.model.SearchResultItem;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

import java.util.*;

/**
 * AnySearch 搜索引擎适配器 — 对齐官方文档 https://www.anysearch.com/docs
 *
 * <p>BaseURL: https://api.anysearch.com
 * <p>Endpoint: POST /v1/search (JSON body)
 * <p>认证（二选一）：
 *   1. Authorization: Bearer {apiKey}（付费/更高并发，推荐）
 *   2. 匿名（不带 Authorization）— 每日免费额度(按 IP)，速率更低
 *
 * <p>请求体：{ query, max_results(1-20), tag(垂直域 code.sub), zone(cn|intl), language, params, format(json|markdown) }
 * <p>响应：{ code, message, request_id, data:{ results:[{title,url,snippet,content}], metadata:{total_results, search_time_ms} } }
 */
@Slf4j
@Component
public class AnySearchProvider extends AbstractSearchProvider {

    @Override
    protected String defaultEngineCode() {
        return "ANYSEARCH";
    }

    @Override
    protected String buildUrl(SearchRequest request, SearchEngineConfig config) {
        String base = normalizeBaseUrl(config.getBaseUrl());
        // 允许用户在 extra.endpoint 自定义端点；默认官方 /v1/search
        String endpoint = null;
        if (config.getExtra() != null && config.getExtra().get("endpoint") instanceof String e) endpoint = e;
        if (endpoint == null || endpoint.isBlank()) endpoint = "/v1/search";
        return base + endpoint;
    }

    @Override
    protected HttpHeaders buildHeaders(SearchEngineConfig config) {
        HttpHeaders h = new HttpHeaders();
        h.setContentType(MediaType.APPLICATION_JSON);
        h.setAccept(List.of(MediaType.APPLICATION_JSON));
        // 支持匿名模式：未配置 Key 时不发 Authorization
        if (config.getApiKey() != null && !config.getApiKey().isBlank()) {
            h.setBearerAuth(config.getApiKey().trim());
        }
        return h;
    }

    @Override
    protected Object buildBody(SearchRequest request) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("query", request.getQuery() == null ? "" : request.getQuery());

        int maxResults = request.getTopK() != null && request.getTopK() > 0 ? request.getTopK() : 10;
        // 官方 1..20 范围
        maxResults = Math.max(1, Math.min(20, maxResults));
        body.put("max_results", maxResults);

        // 语言偏好：官方 language 例如 zh-CN / en
        if (request.getLanguage() != null && !request.getLanguage().isBlank()
                && !"auto".equalsIgnoreCase(request.getLanguage())) {
            body.put("language", mapLanguage(request.getLanguage()));
        }

        // 区域 zone：cn / intl（可通过 request 额外参数控制）
        if (request.getExtra() != null && request.getExtra().get("zone") instanceof String z
                && !z.isBlank()) {
            body.put("zone", z);
        }

        // tag：单个 {domain}.{sub_domain}（官方文档：子域能力标签）
        SearchTagEnum tag = request.tagEnum();
        if (tag != null && tag != SearchTagEnum.GENERAL) {
            String tagCode = mapTag(tag);
            if (tagCode != null) {
                body.put("tag", tagCode);
                // 附带扩展 params（如果对应垂直域有必填参数，可通过 request.extra 传入）
                if (request.getExtra() != null && request.getExtra().get("params") instanceof Map<?, ?> p
                        && !p.isEmpty()) {
                    @SuppressWarnings("unchecked")
                    Map<String, Object> extraParams = new LinkedHashMap<>((Map<String, Object>) p);
                    body.put("params", extraParams);
                }
            }
        }

        // 默认输出 JSON（统一 parseObj）
        body.put("format", "json");
        return body;
    }

    @Override
    protected List<SearchResultItem> extractItems(String rawBody, SearchRequest request) {
        Map<String, Object> root = parseObj(rawBody);
        // AnySearch 官方包装：{ code, data:{ results:[...] }}
        List<Map<String, Object>> list = getNested(root, "data.results", null);
        if (list == null) list = getNested(root, "results", null);
        if (list == null) {
            Object d = root.get("data");
            if (d instanceof List) {
                @SuppressWarnings("unchecked")
                List<Map<String, Object>> l = (List<Map<String, Object>>) d;
                list = l;
            }
        }
        if (list == null) return Collections.emptyList();

        List<SearchResultItem> items = new ArrayList<>(list.size());
        int rank = 1;
        for (Map<String, Object> m : list) {
            String title   = get(m, "title", "");
            String url     = get(m, "url", "");
            String snippet = get(m, "snippet", "");
            if (snippet.isBlank()) snippet = get(m, "content", "");
            String content = get(m, "content", null);
            String source  = get(m, "source", "");
            String publishedAt = get(m, "publishedAt", null);
            if (publishedAt == null) publishedAt = get(m, "date", null);
            String author  = get(m, "author", null);
            Object scoreObj = m.get("score");
            Double rawScore = null;
            if (scoreObj instanceof Number n) rawScore = n.doubleValue();

            String contentType = detectContentType(url, snippet);
            String lang = detectLang(snippet);
            String rawId = urlHash((url == null || url.isBlank()) ? (title + "|" + rank) : url);

            SearchResultItem it = SearchResultItem.builder()
                    .rank(rank++)
                    .title(title)
                    .snippet(snippet)
                    .fullContent(content)
                    .url(url)
                    .source(source)
                    .publishedAt(publishedAt)
                    .author(author)
                    .contentType(contentType)
                    .lang(lang)
                    .score(rawScore)
                    .rawId(rawId)
                    .build();
            items.add(it);
        }
        return items;
    }

    @Override
    protected Double normalizeEngineScore(Double rawScore) {
        // AnySearch 文档未显式给出 score 字段定义，这里按 0-1 → 0-100 归一；缺失时给中性 60
        if (rawScore == null) return 60.0;
        if (rawScore <= 1.0) return Math.max(0.0, Math.min(100.0, rawScore * 100.0));
        return Math.max(0.0, Math.min(100.0, rawScore));
    }

    @Override
    protected Long extractTotal(String rawBody) {
        try {
            Map<String, Object> root = parseObj(rawBody);
            Object total = getNested(root, "data.metadata.total_results", null);
            if (total == null) total = getNested(root, "metadata.total_results", null);
            if (total == null) total = getNested(root, "data.total_results", null);
            if (total == null) total = getNested(root, "total_results", null);
            if (total instanceof Number n) return n.longValue();
            if (total instanceof String s && !s.isBlank()) {
                try { return Long.parseLong(s.replaceAll(",", "")); } catch (Exception ignored) {}
            }
        } catch (Exception ignored) {}
        return null;
    }

    // ---------- 内部 ----------

    /** 官方文档：language 例如 zh-CN / en。将常用缩写映射到官方风格 */
    private static String mapLanguage(String lang) {
        if (lang == null) return null;
        String l = lang.trim().toLowerCase(Locale.ROOT);
        switch (l) {
            case "zh":
            case "zh-cn":
            case "chinese":
            case "cn":
                return "zh-CN";
            case "en":
            case "en-us":
            case "english":
                return "en";
            default:
                return lang;
        }
    }

    /** 将通用 SearchTagEnum 映射到 AnySearch 官方 23 垂直域风格
     *  （23 域示例：finance, academic, security, code, legal, social_media, energy, corporate...）
     *  若用户自定义 tagCode 则直接透传；非通用场景返回 null（走 General Web Search） */
    private static String mapTag(SearchTagEnum tag) {
        if (tag == null) return null;
        String c = tag.getCode();
        if (c == null || c.isBlank()) return null;
        // 如果是形如 "xxx.yyy" 的子域格式，直接透传
        if (c.contains(".")) return c;
        // 否则拼上 code.general 占位，交给上游按官方 tag 规范完善
        return c + ".general";
    }
}
