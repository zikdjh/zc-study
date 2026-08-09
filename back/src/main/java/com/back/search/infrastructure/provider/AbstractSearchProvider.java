package com.back.search.infrastructure.provider;

import com.back.shared.exception.CryptoException;
import com.back.search.domain.port.SearchProvider;
import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchRequest;
import com.back.search.domain.model.SearchResponse;
import com.back.search.domain.model.SearchResultItem;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.*;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.HttpServerErrorException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestTemplate;

import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.*;

/**
 * 搜索 Provider 抽象基类
 *
 * <p>提供通用能力：
 *   1. RestTemplate 构建（按引擎 timeout 配置）
 *   2. 请求模板（buildHeaders / buildBody / buildUrl）
 *   3. 重试循环（默认 2 次，对应 t_model_service.max_retries）
 *   4. 错误归一化（AUTH/TIMEOUT/QUOTA/UPSTREAM/UNKNOWN）
 *   5. 结果归一化（extractItems / normalizeScore）
 *
 * <p>子类只需实现：
 *   {@link #supports(String)}
 *   {@link #buildUrl(SearchRequest, SearchEngineConfig)}
 *   {@link #buildHeaders(SearchEngineConfig)}
 *   {@link #buildBody(SearchRequest)}
 *   {@link #extractItems(String, SearchRequest)}
 *   {@link #normalizeEngineScore(Double)}
 */
@Slf4j
public abstract class AbstractSearchProvider implements SearchProvider {

    protected static final ObjectMapper JSON = new ObjectMapper()
            .configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);

    // ============================================================
    // 模板方法：子类实现
    // ============================================================

    /** 构建请求完整 URL（含 query string） */
    protected abstract String buildUrl(SearchRequest request, SearchEngineConfig config);

    /** 构建请求头（鉴权等） */
    protected abstract HttpHeaders buildHeaders(SearchEngineConfig config);

    /**
     * 构建请求体
     * @return null 表示使用 GET，非 null 表示使用 POST JSON
     */
    protected abstract Object buildBody(SearchRequest request);

    /**
     * 从上游响应 JSON 中抽取并归一化结果列表
     *
     * @param rawBody 上游响应体（JSON 字符串）
     * @param request 原始请求（用于资源类型、topK 等参数）
     * @return 归一化结果项（score 可返回引擎原始分，稍后由 normalizeEngineScore 统一缩放）
     */
    protected abstract List<SearchResultItem> extractItems(String rawBody, SearchRequest request);

    /**
     * 将引擎原始分（不同引擎范围不同）归一化到 0-100
     * 默认实现：原值通过（子类应覆盖）
     */
    protected Double normalizeEngineScore(Double rawScore) {
        if (rawScore == null) return 50.0;
        return Math.max(0.0, Math.min(100.0, rawScore));
    }

    /** 本 Provider 对应的默认 engineCode（大写，如 ANYSEARCH） */
    protected abstract String defaultEngineCode();

    // ============================================================
    // SearchProvider 接口实现
    // ============================================================

    @Override
    public boolean supports(String engineCode) {
        if (engineCode == null) return false;
        return defaultEngineCode().equalsIgnoreCase(engineCode.trim());
    }

    @Override
    public SearchResponse search(SearchRequest request, SearchEngineConfig config) {
        Instant start = Instant.now();
        String engineCode = defaultEngineCode();
        int maxRetries = config.getMaxRetries() != null ? config.getMaxRetries() : 2;

        String lastErrCode = "UNKNOWN";
        String lastErrMsg = null;

        for (int attempt = 1; attempt <= maxRetries + 1; attempt++) {
            try {
                RestTemplate rt = buildRestTemplate(config);
                String url = buildUrl(request, config);
                HttpHeaders headers = buildHeaders(config);
                Object body = buildBody(request);

                log.debug("[SearchProvider-{}] 第{}次调用：url={}", engineCode, attempt, safeUrl(url));

                ResponseEntity<String> resp;
                if (body == null) {
                    RequestEntity<Void> reqEntity = new RequestEntity<>(headers, HttpMethod.GET, URI.create(url));
                    resp = rt.exchange(reqEntity, String.class);
                } else {
                    HttpEntity<Object> httpEntity = new HttpEntity<>(body, headers);
                    resp = rt.postForEntity(url, httpEntity, String.class);
                }

                String rawBody = resp.getBody();
                if (rawBody == null || rawBody.isBlank()) {
                    lastErrCode = "UPSTREAM";
                    lastErrMsg = "上游返回空响应体";
                    continue;
                }

                List<SearchResultItem> items = extractItems(rawBody, request);
                // 统一 score 归一化 & 注入 engineCode
                for (SearchResultItem it : items) {
                    it.setEngineCode(engineCode);
                    it.setScore(normalizeEngineScore(it.getScore()));
                    if (it.getRank() == null) {
                        it.setRank(items.indexOf(it) + 1);
                    }
                }

                long latency = Duration.between(start, Instant.now()).toMillis();
                return SearchResponse.builder()
                        .request(request)
                        .engineCode(engineCode)
                        .upstreamEndpoint(safeUrl(url))
                        .success(true)
                        .items(items)
                        .totalCount(extractTotal(rawBody))
                        .latencyMs(latency)
                        .respondedAt(Instant.now())
                        .build();

            } catch (HttpClientErrorException ex) {
                HttpStatus status = (HttpStatus) ex.getStatusCode();
                if (status == HttpStatus.UNAUTHORIZED || status == HttpStatus.FORBIDDEN) {
                    lastErrCode = "AUTH";
                    lastErrMsg = "鉴权失败: " + ex.getMessage();
                    break; // 鉴权失败不重试
                } else if (status == HttpStatus.TOO_MANY_REQUESTS || status.value() == 429) {
                    lastErrCode = "QUOTA";
                    lastErrMsg = "配额/频率超限: " + ex.getMessage();
                    sleepBackoff(attempt);
                } else {
                    lastErrCode = "UPSTREAM";
                    lastErrMsg = "上游4xx: " + ex.getMessage();
                }
            } catch (HttpServerErrorException ex) {
                lastErrCode = "UPSTREAM";
                lastErrMsg = "上游5xx: " + ex.getMessage();
                sleepBackoff(attempt);
            } catch (ResourceAccessException ex) {
                lastErrCode = "TIMEOUT";
                lastErrMsg = "超时/网络错误: " + ex.getMessage();
                sleepBackoff(attempt);
            } catch (CryptoException ex) {
                lastErrCode = "AUTH";
                lastErrMsg = "签名/密钥错误: " + ex.getMessage();
                break;
            } catch (Exception ex) {
                lastErrCode = "UNKNOWN";
                lastErrMsg = "未知错误: " + ex.getClass().getSimpleName() + ": " + ex.getMessage();
                log.warn("[SearchProvider-{}] 调用异常：{}", engineCode, lastErrMsg, ex);
            }
        }

        long latency = Duration.between(start, Instant.now()).toMillis();
        log.warn("[SearchProvider-{}] 最终失败（attempts={}）：code={} msg={}",
                engineCode, maxRetries + 1, lastErrCode, lastErrMsg);
        return SearchResponse.builder()
                .request(request)
                .engineCode(engineCode)
                .success(false)
                .errorCode(lastErrCode)
                .errorMessage(lastErrMsg)
                .latencyMs(latency)
                .respondedAt(Instant.now())
                .build();
    }

    // ============================================================
    // 通用工具
    // ============================================================

    /** 按引擎配置的 timeoutMs 构建 RestTemplate */
    protected RestTemplate buildRestTemplate(SearchEngineConfig config) {
        int timeout = config.getTimeoutMs() != null && config.getTimeoutMs() > 0 ? config.getTimeoutMs() : 30000;
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(timeout);
        factory.setReadTimeout(timeout);
        return new RestTemplate(factory);
    }

    /** 指数退避（第2次 200ms，第3次 500ms） */
    protected void sleepBackoff(int attempt) {
        try {
            long ms = attempt <= 1 ? 0L : attempt == 2 ? 200L : 500L;
            if (ms > 0) Thread.sleep(ms);
        } catch (InterruptedException ignored) {
            Thread.currentThread().interrupt();
        }
    }

    /** URL 脱敏（移除 query string 中的 api_key/ak/sk 参数） */
    protected String safeUrl(String url) {
        if (url == null) return null;
        try {
            int q = url.indexOf('?');
            if (q < 0) return url;
            String base = url.substring(0, q);
            String qs = url.substring(q + 1);
            String[] pairs = qs.split("&");
            List<String> safePairs = new ArrayList<>();
            for (String p : pairs) {
                int eq = p.indexOf('=');
                String k = eq > 0 ? p.substring(0, eq) : p;
                String lk = k.toLowerCase(Locale.ROOT);
                if (lk.contains("key") || lk.contains("token") || lk.equals("ak") || lk.equals("sk") || lk.equals("secret")) {
                    safePairs.add(k + "=***");
                } else {
                    safePairs.add(p);
                }
            }
            return base + "?" + String.join("&", safePairs);
        } catch (Exception ex) {
            return url;
        }
    }

    /** 从上游响应中提取 totalCount（默认 null，子类可覆盖） */
    protected Long extractTotal(String rawBody) {
        return null;
    }

    /** 通用 JSON 解析 Map */
    protected Map<String, Object> parseObj(String json) {
        try {
            return JSON.readValue(json, new TypeReference<Map<String, Object>>() {});
        } catch (Exception ex) {
            log.warn("[SearchProvider] JSON 解析失败: {}", ex.getMessage());
            return Collections.emptyMap();
        }
    }

    /** 通用 JSON 解析 List<Map> */
    protected List<Map<String, Object>> parseList(String json) {
        try {
            return JSON.readValue(json, new TypeReference<List<Map<String, Object>>>() {});
        } catch (Exception ex) {
            log.warn("[SearchProvider] JSON List 解析失败: {}", ex.getMessage());
            return Collections.emptyList();
        }
    }

    /** 从 Map 安全取值 */
    @SuppressWarnings("unchecked")
    protected <T> T get(Map<String, Object> m, String key, T defaultValue) {
        if (m == null || key == null) return defaultValue;
        Object v = m.get(key);
        if (v == null) return defaultValue;
        try {
            return (T) v;
        } catch (Exception ex) {
            return defaultValue;
        }
    }

    /** 从嵌套路径取值（如 "data.results"） */
    @SuppressWarnings("unchecked")
    protected <T> T getNested(Map<String, Object> m, String dottedPath, T defaultValue) {
        if (m == null || dottedPath == null) return defaultValue;
        String[] keys = dottedPath.split("\\.");
        Object cur = m;
        for (String k : keys) {
            if (cur instanceof Map) {
                cur = ((Map<String, Object>) cur).get(k);
            } else {
                return defaultValue;
            }
            if (cur == null) return defaultValue;
        }
        try {
            return (T) cur;
        } catch (Exception ex) {
            return defaultValue;
        }
    }

    /** 构建 base URL（确保不以 / 结尾） */
    protected static String normalizeBaseUrl(String baseUrl) {
        if (baseUrl == null) return "";
        String trimmed = baseUrl.trim();
        while (trimmed.endsWith("/")) {
            trimmed = trimmed.substring(0, trimmed.length() - 1);
        }
        return trimmed;
    }

    /**
     * 启发式语言检测（基于 snippet 前 100 字符）
     * 中文字符占比 > 30% → zh，否则 en
     */
    protected String detectLang(String snippet) {
        if (snippet == null || snippet.isEmpty()) return "zh";
        int end = Math.min(100, snippet.length());
        String s = snippet.substring(0, end);
        int cn = 0;
        int total = 0;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (Character.isLetter(c)) {
                total++;
                if (c >= '\u4e00' && c <= '\u9fff') cn++;
            }
        }
        if (total == 0) return "zh";
        return (cn * 1.0 / total) > 0.3 ? "zh" : "en";
    }

    /**
     * 启发式 content-type 检测
     * 基于 URL + snippet 关键字
     */
    protected String detectContentType(String url, String snippet) {
        String u = url == null ? "" : url.toLowerCase(Locale.ROOT);
        String s = snippet == null ? "" : snippet.toLowerCase(Locale.ROOT);

        if (u.contains("github.com") || u.contains("gitee.com") || u.contains("/blob/") || s.contains("```") || s.contains("function") || s.contains("import ")) {
            return "code";
        }
        if (u.contains("arxiv.org") || u.contains("doi.org") || u.contains("paper") || u.contains("researchgate")) {
            return "paper";
        }
        if (u.contains("stackoverflow.com") || u.contains("segmentfault.com") || u.contains("/questions/") || s.contains("q:") || s.contains("answer")) {
            return "faq";
        }
        if (u.contains("doc") || u.contains("docs") || u.contains("developer.mozilla") || u.contains("readthedocs")) {
            return "doc";
        }
        if (u.contains("tutorial") || u.contains("guide") || s.contains("步骤") || s.contains("install") || s.contains("教程") || s.contains("指南")) {
            return "tutorial";
        }
        if (u.contains("news") || u.contains("/news/") || u.contains("article") || s.contains("月") || s.contains("日电")) {
            return "news";
        }
        if (u.contains("youtube.com") || u.contains("bilibili.com") || u.contains("video")) {
            return "video";
        }
        return "article";
    }

    /** 计算 URL 哈希作为去重 rawId */
    protected String urlHash(String url) {
        if (url == null) return UUID.randomUUID().toString();
        try {
            byte[] bytes = java.security.MessageDigest.getInstance("MD5")
                    .digest(url.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : bytes) sb.append(String.format("%02x", b));
            return sb.toString();
        } catch (Exception ex) {
            return String.valueOf(url.hashCode());
        }
    }
}
