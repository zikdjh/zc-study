package com.back.search.infrastructure.provider;

import com.back.shared.enums.SearchTagEnum;
import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchRequest;
import com.back.search.domain.model.SearchResultItem;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestTemplate;

import java.time.Instant;
import java.util.*;

/**
 * Tavily 搜索引擎适配器 — 对齐官方文档
 *   REST API:    https://docs.tavily.com/documentation/api-reference/endpoint/search
 *   OpenAPI:     https://docs.tavily.com/documentation/api-reference/openapi.json
 *
 * <p>BaseURL: https://api.tavily.com
 * <p>Endpoint: POST /search
 * <p>认证（两种官方都支持，本 Provider 同时发 header + body，任一生效即可）：
 *   <ul>
 *     <li>Authorization: Bearer tvly-xxx</li>
 *     <li>请求体顶层 api_key="tvly-xxx"（官方更推荐；HTTP log 不会出现在反向代理 header 日志中）</li>
 *   </ul>
 *
 * <p>请求体（官方枚举严格对齐）：
 * <pre>
 * {
 *   "api_key": "tvly-xxx(推荐注入 body)",
 *   "query": "必选",
 *   "search_depth": "basic(默认, 1 Credit) | advanced(2 Credit, 更高精度)",  — 注意 2025/10 文档已只支持 basic/advanced
 *   "max_results": 0~20 (默认 5)
 *   "topic": "general(默认) | news | finance"     — 2025/10 文档仅这 3 个
 *   "time_range": "day|week|month|year|d|w|m|y"   — 可选项
 *   "start_date": "YYYY-MM-DD",  "end_date": "YYYY-MM-DD"   — 可选
 *   "include_answer": false | true | "basic" | "advanced"   — 是否让 LLM 直接生成答案
 *   "include_raw_content": false | true | "markdown" | "text"  — 返回清洗后的正文
 *   "include_images": false,
 *   "include_image_descriptions": false,
 *   "include_domains": ["..."],  "exclude_domains": ["..."]
 * }
 * </pre>
 *
 * <p>响应结果：
 * <pre>
 * {
 *   "answer": "...",
 *   "query": "...",
 *   "response_time": 0.42,
 *   "results": [ { "title", "url", "content", "score" } ],
 *   "images": [ { "url", "description" } ],
 *   "follow_up_questions": [...]
 * }
 * </pre>
 *
 * <p>免费额度：Free Tier 每月 5 次；生产按 Credit 计费 (basic=1, advanced=2)
 */
@Slf4j
@Component
public class TavilySearchProvider extends AbstractSearchProvider {

    @Override
    protected String defaultEngineCode() {
        return "TAVILY";
    }

    @Override
    protected String buildUrl(SearchRequest request, SearchEngineConfig config) {
        String base = normalizeBaseUrl(config.getBaseUrl());
        String endpoint = null;
        if (config.getExtra() != null && config.getExtra().get("endpoint") instanceof String e
                && !e.isBlank()) endpoint = e;
        if (endpoint == null || endpoint.isBlank()) endpoint = "/search";
        return base + endpoint;
    }

    @Override
    protected HttpHeaders buildHeaders(SearchEngineConfig config) {
        HttpHeaders h = new HttpHeaders();
        h.setContentType(MediaType.APPLICATION_JSON);
        h.setAccept(List.of(MediaType.APPLICATION_JSON));
        if (config.getApiKey() != null && !config.getApiKey().isBlank()) {
            // 官方 OpenAPI: bearerAuth = Bearer <token>
            h.setBearerAuth(config.getApiKey().trim());
        }
        return h;
    }

    @Override
    protected Object buildBody(SearchRequest request) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("query", request.getQuery() == null ? "" : request.getQuery());

        // search_depth：官方仅 basic / advanced 两项；旧的 fast/ultra-fast 已不被 OpenAPI 接受
        String depth = resolveDepth(request);
        body.put("search_depth", depth);

        // max_results：0..20
        int max = request.getTopK() != null && request.getTopK() > 0 ? request.getTopK() : 5;
        max = Math.max(0, Math.min(20, max));
        body.put("max_results", max);

        // topic：general / news / finance（严格枚举，写其他会被上游拒绝）
        body.put("topic", resolveTopic(request));

        // time_range：官方枚举 day|week|month|year
        String timeRange = resolveTimeRange(request);
        if (timeRange != null && !timeRange.isBlank()) body.put("time_range", timeRange);

        // start_date / end_date（YYYY-MM-DD，如传入）
        if (request.getExtra() != null) {
            Object sd = request.getExtra().get("start_date");
            if (sd instanceof String s && !s.isBlank()) body.put("start_date", s);
            Object ed = request.getExtra().get("end_date");
            if (ed instanceof String s && !s.isBlank()) body.put("end_date", s);

            // include_domains / exclude_domains（List<String> 或 逗号分隔字符串）
            Object id = request.getExtra().get("include_domains");
            Object ed2 = request.getExtra().get("exclude_domains");
            if (id != null) body.put("include_domains", normalizeDomainList(id));
            if (ed2 != null) body.put("exclude_domains", normalizeDomainList(ed2));
        }

        // include_answer：默认关闭，可通过 extra 打开（basic/advanced 都允许）
        Object ans = request.getExtra() == null ? null : request.getExtra().get("include_answer");
        if (ans == null) body.put("include_answer", false);
        else if (ans instanceof Boolean b) body.put("include_answer", b);
        else body.put("include_answer", String.valueOf(ans));

        // include_raw_content：默认关闭，如需要正文清洗内容时开启(建议 markdown)
        Object raw = request.getExtra() == null ? null : request.getExtra().get("include_raw_content");
        if (raw == null) body.put("include_raw_content", false);
        else if (raw instanceof Boolean b) body.put("include_raw_content", b);
        else body.put("include_raw_content", String.valueOf(raw));

        body.put("include_images", false);
        body.put("include_image_descriptions", false);

        // 注意：不要在这里注入 api_key，统一在 search() 重写中注入，避免日志打印泄露
        return body;
    }

    // ========== 主 search()：注入 body.api_key + 处理上游结果 + 通用重试/归一 ==========

    @Override
    public com.back.search.domain.model.SearchResponse search(SearchRequest request, SearchEngineConfig config) {
        Instant start = Instant.now();
        String engineCode = defaultEngineCode();
        int maxRetries = config.getMaxRetries() != null ? config.getMaxRetries() : 2;
        String lastErrCode = "UNKNOWN";
        String lastErrMsg = null;

        for (int attempt = 1; attempt <= maxRetries + 1; attempt++) {
            try {
                RestTemplate rt = buildRestTemplate(config);
                String url = buildUrl(request, config);
                @SuppressWarnings("unchecked")
                Map<String, Object> bodyMap = (Map<String, Object>) buildBody(request);
                // 注入 body 顶层 api_key
                if (config.getApiKey() != null && !config.getApiKey().isBlank()) {
                    bodyMap.putIfAbsent("api_key", config.getApiKey().trim());
                }
                String bodyJson = JSON.writeValueAsString(bodyMap);

                HttpHeaders headers = buildHeaders(config);
                HttpEntity<String> entity = new HttpEntity<>(bodyJson, headers);
                log.debug("[SearchProvider-TAVILY] 第{}次调用 url={}", attempt, safeUrl(url));

                ResponseEntity<String> resp = rt.postForEntity(url, entity, String.class);
                String rawBody = resp.getBody();
                if (rawBody == null || rawBody.isBlank()) {
                    lastErrCode = "UPSTREAM"; lastErrMsg = "上游返回空响应体"; continue;
                }

                List<SearchResultItem> items = extractItems(rawBody, request);
                for (int i = 0; i < items.size(); i++) {
                    SearchResultItem it = items.get(i);
                    it.setEngineCode(engineCode);
                    it.setScore(normalizeEngineScore(it.getScore()));
                    if (it.getRank() == null) it.setRank(i + 1);
                }

                long latency = java.time.Duration.between(start, Instant.now()).toMillis();
                Long total = extractTotal(rawBody);
                return com.back.search.domain.model.SearchResponse.builder()
                        .request(request).engineCode(engineCode).upstreamEndpoint(safeUrl(url))
                        .success(true).items(items).totalCount(total)
                        .latencyMs(latency).respondedAt(Instant.now()).build();

            } catch (org.springframework.web.client.HttpClientErrorException ex) {
                int code = ex.getStatusCode().value();
                if (code == 401 || code == 403) {
                    lastErrCode = "AUTH"; lastErrMsg = "鉴权失败(4xx-" + code + "): " + ex.getMessage(); break;
                } else if (code == 429) {
                    lastErrCode = "QUOTA"; lastErrMsg = "配额超限/限流(429): " + ex.getMessage(); sleepBackoff(attempt);
                } else {
                    lastErrCode = "UPSTREAM"; lastErrMsg = "上游4xx(" + code + "): " + ex.getMessage();
                }
            } catch (org.springframework.web.client.HttpServerErrorException ex) {
                lastErrCode = "UPSTREAM"; lastErrMsg = "上游5xx: " + ex.getMessage(); sleepBackoff(attempt);
            } catch (org.springframework.web.client.ResourceAccessException ex) {
                lastErrCode = "TIMEOUT"; lastErrMsg = "超时/网络错误: " + ex.getMessage(); sleepBackoff(attempt);
            } catch (Exception ex) {
                lastErrCode = "UNKNOWN";
                lastErrMsg = "未知错误: " + ex.getClass().getSimpleName() + ": " + ex.getMessage();
                log.warn("[SearchProvider-TAVILY] {}", lastErrMsg, ex);
            }
        }
        long latency = java.time.Duration.between(start, Instant.now()).toMillis();
        return com.back.search.domain.model.SearchResponse.fail(request, engineCode, lastErrCode, lastErrMsg, latency);
    }

    // ========== 结果解析 + 总数 ==========

    @Override
    protected List<SearchResultItem> extractItems(String rawBody, SearchRequest request) {
        Map<String, Object> root = parseObj(rawBody);
        List<Map<String, Object>> list = getNested(root, "results", null);
        if (list == null) list = getNested(root, "data.results", null);
        if (list == null) return Collections.emptyList();

        List<SearchResultItem> items = new ArrayList<>(list.size());
        int rank = 1;
        for (Map<String, Object> m : list) {
            String title   = get(m, "title", "");
            String url     = get(m, "url", "");
            String content = get(m, "content", "");
            String snippet = content;
            if (snippet.isBlank()) snippet = get(m, "snippet", "");
            String source  = get(m, "source", "");
            if (source.isBlank()) source = domainOf(url);
            String publishedAt = get(m, "published_date", null);
            if (publishedAt == null) publishedAt = get(m, "date", null);
            Object scoreObj = m.get("score");
            Double rawScore = null;
            if (scoreObj instanceof Number n) rawScore = n.doubleValue();
            // 生产建议：相关性阈值 0.3 以下不保留（但 extract 时保留，调用方自行过滤）
            String contentType = detectContentType(url, snippet);
            String lang = detectLang(snippet);
            String rawId = urlHash((url == null || url.isBlank()) ? (title + "|" + rank) : url);

            items.add(SearchResultItem.builder()
                    .rank(rank++)
                    .title(title)
                    .snippet(snippet)
                    .fullContent(content)
                    .url(url)
                    .source(source)
                    .publishedAt(publishedAt)
                    .contentType(contentType)
                    .lang(lang)
                    .score(rawScore)
                    .rawId(rawId)
                    .build());
        }
        return items;
    }

    @Override
    protected Double normalizeEngineScore(Double rawScore) {
        // Tavily 官方 score ∈ [0,1]，生产建议 ≥0.3 才保留。这里线性映射到 0-100；缺失时偏低 55
        if (rawScore == null) return 55.0;
        return Math.max(0.0, Math.min(100.0, rawScore * 100.0));
    }

    @Override
    protected Long extractTotal(String rawBody) {
        try {
            Map<String, Object> root = parseObj(rawBody);
            List<?> results = getNested(root, "results", null);
            if (results != null) return (long) results.size();
        } catch (Exception ignored) {}
        return null;
    }

    // ========== 内部 ==========

    private static String domainOf(String url) {
        if (url == null || url.isBlank()) return "";
        try {
            java.net.URI u = java.net.URI.create(url);
            String host = u.getHost();
            if (host == null) return "";
            if (host.startsWith("www.")) host = host.substring(4);
            return host;
        } catch (Exception ex) { return ""; }
    }

    private static List<String> normalizeDomainList(Object v) {
        if (v instanceof List) {
            @SuppressWarnings("unchecked")
            List<Object> lv = (List<Object>) v;
            List<String> out = new ArrayList<>(lv.size());
            for (Object o : lv) { if (o != null) out.add(String.valueOf(o)); }
            return out;
        }
        if (v instanceof String s) {
            if (s.isBlank()) return List.of();
            String[] arr = s.split(",");
            List<String> out = new ArrayList<>(arr.length);
            for (String a : arr) { if (a != null && !a.isBlank()) out.add(a.trim()); }
            return out;
        }
        return List.of();
    }

    /**
     * 官方仅支持 basic(默认, 1 Credit) / advanced(2 Credits, 更慢更准)
     * 旧实现中的 fast/ultra-fast 在当前 OpenAPI schema 中已不存在，回退到 basic
     */
    private static String resolveDepth(SearchRequest request) {
        String depth = null;
        if (request.getExtra() != null && request.getExtra().get("search_depth") instanceof String d
                && !d.isBlank()) depth = d.trim().toLowerCase(Locale.ROOT);
        if (request.getTagEnumCode() != null) {
            SearchTagEnum tag = request.tagEnum();
            if (tag == SearchTagEnum.ACADEMIC || tag == SearchTagEnum.LEGAL
                    || tag == SearchTagEnum.SECURITY) {
                return "advanced";
            }
        }
        if ("advanced".equalsIgnoreCase(depth)) return "advanced";
        if ("basic".equalsIgnoreCase(depth)) return "basic";
        if (depth != null) {
            // 传入非支持的 fast/ultra-fast：按 closest 语义，advanced 比 basic 更耗时但更准；
            // 但官方不再支持，统一退回到 basic 并记录 debug
            log.debug("[Tavily] 传入了已废弃 search_depth={}，降级为 basic", depth);
        }
        return "basic";
    }

    /** 官方 topic 仅 3 个枚举：general | news | finance（严格大小写） */
    private static String resolveTopic(SearchRequest request) {
        String topic = null;
        if (request.getExtra() != null && request.getExtra().get("topic") instanceof String t
                && !t.isBlank()) topic = t.trim().toLowerCase(Locale.ROOT);
        SearchTagEnum tag = request.tagEnum();
        if (tag != null) {
            if (tag == SearchTagEnum.NEWS) return "news";
            if (tag == SearchTagEnum.FINANCE) return "finance";
        }
        if ("news".equalsIgnoreCase(topic)) return "news";
        if ("finance".equalsIgnoreCase(topic)) return "finance";
        return "general";
    }

    /** 官方 time_range 枚举：day / week / month / year（或单字母简写 d w m y） */
    private static String resolveTimeRange(SearchRequest request) {
        if (request.getExtra() != null && request.getExtra().get("time_range") instanceof String tr
                && !tr.isBlank()) return tr.trim().toLowerCase(Locale.ROOT);
        String tr = request.getTimeRange();
        if (tr == null || tr.isBlank()) return null;
        switch (tr.trim().toLowerCase(Locale.ROOT)) {
            case "day":
            case "d":
            case "1d":
                return "day";
            case "week":
            case "w":
            case "7d":
                return "week";
            case "month":
            case "m":
            case "30d":
                return "month";
            case "year":
            case "y":
            case "365d":
                return "year";
            default:
                return null; // Tavily 不支持区间表达式，只能通过 start_date + end_date
        }
    }
}
