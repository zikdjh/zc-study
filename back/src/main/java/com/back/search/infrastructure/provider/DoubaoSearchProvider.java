package com.back.search.infrastructure.provider;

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

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.net.URI;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Instant;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.*;

/**
 * 豆包联网搜索适配器 — 对齐火山引擎官方文档 https://www.volcengine.com/docs/87772/2272953
 *
 * <p>官方提供 2 种接入方式，本 Provider 通过 extra_config.auth_mode 切换：
 * <table border="1">
 *   <tr><th>auth_mode</th><th>BaseURL</th><th>端点</th><th>鉴权</th></tr>
 *   <tr>
 *     <td>API_KEY（推荐，默认）</td>
 *     <td>https://open.feedcoopapi.com</td>
 *     <td>POST /search_api/web_search</td>
 *     <td>Authorization: Bearer &lt;API_KEY&gt;  (Key 写入 t_model_key)</td>
 *   </tr>
 *   <tr>
 *     <td>IAM_SIGNED（主/子账号 AK/SK 更细粒度权限）</td>
 *     <td>https://mercury.volcengineapi.com</td>
 *     <td>POST ?Action=WebSearch&amp;Version=2025-01-01</td>
 *     <td>火山 SignerV4 (HMAC-SHA256), ServiceName=volc_torchlight_api (AK/SK 存 extra_config)</td>
 *   </tr>
 * </table>
 *
 * <p>请求体 JSON 顶层字段（豆包搜索官方）：
 * <pre>
 * {
 *   "Query": "必传(1~100字符)",
 *   "SearchType": "web | web_summary(需开通总结版)",
 *   "Count": 1~50, 默认 10,
 *   "Filter": {
 *     "NeedContent": bool, "NeedUrl": bool,
 *     "Sites": "aliyun.com|mp.qq.com", "BlockHosts": "...",
 *     "AuthInfoLevel": 0|1, "NeedSummary": true|false,
 *     "TimeRange": "OneDay|OneWeek|OneMonth|OneYear|YYYY-MM-DD..YYYY-MM-DD"
 *   },
 *   "QueryControl": { "QueryRewrite": bool }
 * }
 * </pre>
 */
@Slf4j
@Component
public class DoubaoSearchProvider extends AbstractSearchProvider {

    // ====== IAM_SIGNED 模式用：火山 SignerV4 参数（官方 doc 87772） ======
    private static final String ALGORITHM = "HMAC-SHA256";
    /** 豆包搜索 ServiceName：volc_torchlight_api（非 ml_platform） */
    private static final String SIGN_SERVICE = "volc_torchlight_api";
    private static final String SIGN_REGION   = "cn-beijing";
    private static final DateTimeFormatter DATE_FMT = DateTimeFormatter.ofPattern("yyyyMMdd").withZone(ZoneOffset.UTC);
    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyyMMdd'T'HHmmss'Z'").withZone(ZoneOffset.UTC);

    /** auth_mode 枚举（大小写不敏感） */
    private static final String MODE_API_KEY   = "API_KEY";
    private static final String MODE_IAM       = "IAM_SIGNED";

    @Override
    protected String defaultEngineCode() {
        return "DOUBAO";
    }

    // ========== 模板方法：URL / Headers(API_KEY 模式) / Body ==========

    @Override
    protected String buildUrl(SearchRequest request, SearchEngineConfig config) {
        String mode = resolveAuthMode(config);
        String base = normalizeBaseUrl(config.getBaseUrl());

        String endpoint = null;
        if (config.getExtra() != null && config.getExtra().get("endpoint") instanceof String e
                && !e.isBlank()) endpoint = e;

        if (MODE_API_KEY.equalsIgnoreCase(mode)) {
            if (endpoint == null) endpoint = "/search_api/web_search";
            return base + endpoint;
        }
        // IAM_SIGNED 模式：query string 官方要求 Action + Version
        if (endpoint == null) endpoint = "";
        String sep = (base.contains("?") ? "&" : "?");
        return base + endpoint + sep + "Action=WebSearch&Version=2025-01-01";
    }

    @Override
    protected HttpHeaders buildHeaders(SearchEngineConfig config) {
        HttpHeaders h = new HttpHeaders();
        h.setContentType(MediaType.APPLICATION_JSON);
        h.setAccept(List.of(MediaType.APPLICATION_JSON));
        String mode = resolveAuthMode(config);
        if (MODE_API_KEY.equalsIgnoreCase(mode)) {
            if (config.getApiKey() != null && !config.getApiKey().isBlank()) {
                h.setBearerAuth(config.getApiKey().trim());
            }
        } else {
            // IAM 签名模式：需要 Host 头，真正的签名头在 buildSignedHeaders 中补
            h.set("Host", extractHost(config.getBaseUrl()));
        }
        return h;
    }

    @Override
    protected Object buildBody(SearchRequest request) {
        Map<String, Object> body = new LinkedHashMap<>();
        String q = request.getQuery() == null ? "" : request.getQuery();
        // 官方 Query 限制 1~100 字符（过长截断）
        if (q.length() > 100) q = q.substring(0, 100);
        body.put("Query", q);

        boolean wantSummary = Boolean.TRUE.equals(request.getExtra() == null
                ? Boolean.FALSE : request.getExtra().get("want_summary"));
        // SearchType：默认 web；要 LLM 总结时使用 web_summary
        body.put("SearchType", wantSummary ? "web_summary" : "web");

        int count = request.getTopK() != null && request.getTopK() > 0 ? request.getTopK() : 10;
        count = Math.max(1, Math.min(50, count));
        body.put("Count", count);

        // Filter 段
        Map<String, Object> filter = new LinkedHashMap<>();
        filter.put("NeedSummary", wantSummary); // web_summary 要求 true
        filter.put("NeedContent", Boolean.TRUE.equals(request.getExtra() == null
                ? Boolean.FALSE : request.getExtra().get("need_content")));
        if (request.getExtra() != null) {
            Object needUrl = request.getExtra().get("need_url");
            if (needUrl instanceof Boolean) filter.put("NeedUrl", needUrl);
            Object sites = request.getExtra().get("sites");
            if (sites instanceof String s && !s.isBlank()) filter.put("Sites", s);
            Object block = request.getExtra().get("block_hosts");
            if (block instanceof String s && !s.isBlank()) filter.put("BlockHosts", s);
            Object auth = request.getExtra().get("auth_info_level");
            if (auth instanceof Number n) filter.put("AuthInfoLevel", n.intValue());
        }
        // TimeRange：映射到豆包官方 OneDay/OneWeek/OneMonth/OneYear 或区间
        String tr = resolveTimeRange(request);
        if (tr != null && !tr.isBlank()) filter.put("TimeRange", tr);

        body.put("Filter", filter);

        // QueryControl.QueryRewrite（默认关闭，开了增加耗时）
        boolean rewrite = Boolean.TRUE.equals(request.getExtra() == null
                ? Boolean.FALSE : request.getExtra().get("query_rewrite"));
        if (rewrite) {
            Map<String, Object> qc = new LinkedHashMap<>();
            qc.put("QueryRewrite", true);
            body.put("QueryControl", qc);
        }
        return body;
    }

    // ========== 主 search()：根据 auth_mode 分派 ==========

    @Override
    public com.back.search.domain.model.SearchResponse search(SearchRequest request, SearchEngineConfig config) {
        String mode = resolveAuthMode(config);
        if (MODE_IAM.equalsIgnoreCase(mode)) {
            return searchIamSigned(request, config);
        }
        // API_KEY 模式：父类模板方法已对齐（buildUrl/buildHeaders/buildBody 全部按 API_KEY 写）
        return super.search(request, config);
    }

    // ========== IAM_SIGNED 模式：SignerV4 + 完整重发重试循环 ==========

    private com.back.search.domain.model.SearchResponse searchIamSigned(SearchRequest request, SearchEngineConfig config) {
        Instant start = Instant.now();
        String engineCode = defaultEngineCode();
        int maxRetries = config.getMaxRetries() != null ? config.getMaxRetries() : 2;
        String lastErrCode = "UNKNOWN";
        String lastErrMsg = null;

        for (int attempt = 1; attempt <= maxRetries + 1; attempt++) {
            try {
                RestTemplate rt = buildRestTemplate(config);
                String url = buildUrl(request, config);
                Object body = buildBody(request);
                String bodyJson = body == null ? "" : JSON.writeValueAsString(body);

                HttpHeaders headers = buildSignedHeaders(config, url, bodyJson);
                HttpEntity<String> entity = new HttpEntity<>(bodyJson, headers);

                log.debug("[SearchProvider-DOUBAO(IAM)] 第{}次 V4签名 url={}", attempt, safeUrl(url));

                ResponseEntity<String> resp = rt.postForEntity(url, entity, String.class);
                String rawBody = resp.getBody();
                if (rawBody == null || rawBody.isBlank()) {
                    lastErrCode = "UPSTREAM"; lastErrMsg = "上游返回空响应体"; continue;
                }

                List<SearchResultItem> items = extractItems(rawBody, request);
                postFillItems(items, engineCode);
                long latency = java.time.Duration.between(start, Instant.now()).toMillis();

                return com.back.search.domain.model.SearchResponse.builder()
                        .request(request).engineCode(engineCode).upstreamEndpoint(safeUrl(url))
                        .success(true).items(items).totalCount(extractTotal(rawBody))
                        .latencyMs(latency).respondedAt(Instant.now()).build();

            } catch (org.springframework.web.client.HttpClientErrorException ex) {
                int code = ex.getStatusCode().value();
                if (code == 401 || code == 403) {
                    lastErrCode = "AUTH"; lastErrMsg = "IAM 签名/鉴权失败: " + ex.getMessage(); break;
                } else if (code == 429) {
                    lastErrCode = "QUOTA"; lastErrMsg = "配额/频率超限: " + ex.getMessage(); sleepBackoff(attempt);
                } else {
                    lastErrCode = "UPSTREAM"; lastErrMsg = "上游4xx(" + code + "): " + ex.getMessage();
                }
            } catch (org.springframework.web.client.HttpServerErrorException ex) {
                lastErrCode = "UPSTREAM"; lastErrMsg = "上游5xx: " + ex.getMessage(); sleepBackoff(attempt);
            } catch (org.springframework.web.client.ResourceAccessException ex) {
                lastErrCode = "TIMEOUT"; lastErrMsg = "超时/网络错误: " + ex.getMessage(); sleepBackoff(attempt);
            } catch (Exception ex) {
                lastErrCode = "UNKNOWN";
                lastErrMsg = "IAM 签名/调用异常: " + ex.getClass().getSimpleName() + ": " + ex.getMessage();
                log.warn("[SearchProvider-DOUBAO(IAM)] {}", lastErrMsg, ex);
            }
        }
        long latency = java.time.Duration.between(start, Instant.now()).toMillis();
        return com.back.search.domain.model.SearchResponse.fail(request, engineCode, lastErrCode, lastErrMsg, latency);
    }

    // ========== 结果解析 + 总数 ==========

    @Override
    protected List<SearchResultItem> extractItems(String rawBody, SearchRequest request) {
        Map<String, Object> root = parseObj(rawBody);
        // 官方 API_KEY 模式返回格式示例（Result 段），IAM 模式相似
        List<Map<String, Object>> list = getNested(root, "Result.Items", null);
        if (list == null) list = getNested(root, "Result.WebResults", null);
        if (list == null) list = getNested(root, "data.results", null);
        if (list == null) list = getNested(root, "Result.WebPages", null);
        if (list == null) list = getNested(root, "Items", null);
        if (list == null) list = getNested(root, "results", null);
        if (list == null) list = getNested(root, "items", null);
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
            String title   = firstNonBlank(m, "Title", "title", "name");
            String url     = firstNonBlank(m, "Url", "url", "link");
            String snippet = firstNonBlank(m, "Snippet", "snippet", "Summary", "summary", "content", "Abstract", "abstract");
            String summary = firstNonBlank(m, "Summary", "summary", "content");
            String source  = firstNonBlank(m, "SiteName", "site_name", "Source", "source", "site");
            String publishedAt = firstNonBlank(m, "PublishTime", "publish_time", "date", "datePublished");
            String author  = firstNonBlank(m, "Author", "author");
            Object scoreObj = firstPresent(m, "Score", "score", "Relevance", "relevance", "RankScore", "rank_score");
            Double rawScore = null;
            if (scoreObj instanceof Number n) rawScore = n.doubleValue();

            String contentType = detectContentType(url, snippet);
            String lang = detectLang(snippet);
            String rawId = urlHash((url == null || url.isBlank()) ? (title + "|" + rank) : url);

            items.add(SearchResultItem.builder()
                    .rank(rank++)
                    .title(title)
                    .snippet(snippet)
                    .fullContent(summary)
                    .url(url)
                    .source(source)
                    .publishedAt(publishedAt)
                    .author(author)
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
        if (rawScore == null) return 70.0;
        if (rawScore <= 1.0) return Math.max(0.0, Math.min(100.0, rawScore * 100.0));
        if (rawScore <= 5.0) return Math.max(0.0, Math.min(100.0, rawScore * 20.0));
        return Math.max(0.0, Math.min(100.0, rawScore));
    }

    @Override
    protected Long extractTotal(String rawBody) {
        try {
            Map<String, Object> root = parseObj(rawBody);
            Object total = getNested(root, "Result.TotalCount", null);
            if (total == null) total = getNested(root, "Result.ResultCount", null);
            if (total == null) total = getNested(root, "Result.Total", null);
            if (total == null) total = getNested(root, "data.total", null);
            if (total == null) total = getNested(root, "total", null);
            if (total instanceof Number n) return n.longValue();
            if (total instanceof String s && !s.isBlank()) {
                try { return Long.parseLong(s.replaceAll(",", "")); } catch (Exception ignored) {}
            }
        } catch (Exception ignored) {}
        return null;
    }

    // ========== 辅助方法 ==========

    private static void postFillItems(List<SearchResultItem> items, String engineCode) {
        for (int i = 0; i < items.size(); i++) {
            SearchResultItem it = items.get(i);
            it.setEngineCode(engineCode);
            if (it.getScore() != null) {
                // 延迟归一化交给基类：这里直接通过 Abstract 的 normalizeEngineScore
                // （因为 Doubao 重写了 search，所以这里手动调用 normalize）
                // 用一个匿名实例来访问 normalizeEngineScore 是不方便的，直接在基类定义的逻辑里复用：
                // Doubao 的 normalizeEngineScore 是 static-等价 的，这里直接重算
                Double raw = it.getScore();
                Double normalized;
                if (raw <= 1.0) normalized = Math.max(0.0, Math.min(100.0, raw * 100.0));
                else if (raw <= 5.0) normalized = Math.max(0.0, Math.min(100.0, raw * 20.0));
                else normalized = Math.max(0.0, Math.min(100.0, raw));
                it.setScore(normalized);
            } else {
                it.setScore(70.0);
            }
            if (it.getRank() == null) it.setRank(i + 1);
        }
    }

    private static String resolveAuthMode(SearchEngineConfig config) {
        String mode = null;
        if (config.getExtra() != null && config.getExtra().get("auth_mode") instanceof String m) mode = m;
        if (mode == null || mode.isBlank()) {
            // 兼容：没有显式 mode 时，如果配置了 AK/SK 则走 IAM，否则 API_KEY
            boolean hasAkSk = (config.getAk() != null && !config.getAk().isBlank())
                    || (config.getSk() != null && !config.getSk().isBlank());
            mode = hasAkSk ? MODE_IAM : MODE_API_KEY;
        }
        return mode;
    }

    private static String resolveTimeRange(SearchRequest request) {
        if (request.getExtra() != null && request.getExtra().get("time_range") instanceof String tr
                && !tr.isBlank()) return tr;
        if (request.getExtra() != null && request.getExtra().get("TimeRange") instanceof String tr
                && !tr.isBlank()) return tr;
        String tr = request.getTimeRange();
        if (tr == null || tr.isBlank()) return null;
        String t = tr.trim();
        // 允许直接给 "OneDay" 这类豆包官方值，透传
        if (t.startsWith("OneDay") || t.startsWith("OneWeek") || t.startsWith("OneMonth")
                || t.startsWith("OneYear") || t.contains("..")) return t;
        // 通用短名映射
        switch (t.toLowerCase(Locale.ROOT)) {
            case "day":   case "d": case "1d": return "OneDay";
            case "week":  case "w": case "7d": return "OneWeek";
            case "month": case "m": case "30d": return "OneMonth";
            case "year":  case "y": case "365d": return "OneYear";
            default: return t;
        }
    }

    private static String firstNonBlank(Map<String, Object> m, String... keys) {
        for (String k : keys) {
            Object v = m.get(k);
            if (v instanceof String s && !s.isBlank()) return s;
        }
        return "";
    }

    private static Object firstPresent(Map<String, Object> m, String... keys) {
        for (String k : keys) {
            Object v = m.get(k);
            if (v != null) return v;
        }
        return null;
    }

    // ========== 火山 SignerV4（IAM_SIGNED 用） ==========

    private HttpHeaders buildSignedHeaders(SearchEngineConfig config, String url, String bodyJson) throws Exception {
        String ak = config.getAk();
        String sk = config.getSk();
        if (ak == null || ak.isBlank() || sk == null || sk.isBlank()) {
            throw new com.back.shared.exception.CryptoException("Doubao IAM 模式需要 AK/SK，当前配置为空");
        }

        Instant now = Instant.now();
        String date = DATE_FMT.format(now);
        String time = TIME_FMT.format(now);
        URI uri = URI.create(url);
        String host = uri.getHost() + (uri.getPort() > 0 ? ":" + uri.getPort() : "");
        String canonicalUri = uri.getPath().isBlank() ? "/" : uri.getPath();
        String canonicalQuery = uri.getQuery() == null ? "" : canonicalQueryString(uri.getQuery());

        String payloadHash = sha256Hex(bodyJson == null ? "" : bodyJson);
        String canonicalHeaders = "content-type:application/json\nhost:" + host
                + "\nx-content-sha256:" + payloadHash + "\nx-date:" + time + "\n";
        String signedHeaders = "content-type;host;x-content-sha256;x-date";

        String canonicalRequest = "POST\n" + canonicalUri + "\n" + canonicalQuery + "\n"
                + canonicalHeaders + "\n" + signedHeaders + "\n" + payloadHash;

        String credentialScope = date + "/" + SIGN_REGION + "/" + SIGN_SERVICE + "/request";
        String stringToSign = ALGORITHM + "\n" + time + "\n" + credentialScope + "\n" + sha256Hex(canonicalRequest);

        byte[] kDate    = hmacSha256(sk.getBytes(StandardCharsets.UTF_8), date);
        byte[] kRegion  = hmacSha256(kDate, SIGN_REGION);
        byte[] kService = hmacSha256(kRegion, SIGN_SERVICE);
        byte[] kSigning = hmacSha256(kService, "request");
        String signature = bytesToHex(hmacSha256(kSigning, stringToSign));

        String authorization = ALGORITHM + " Credential=" + ak + "/" + credentialScope
                + ", SignedHeaders=" + signedHeaders
                + ", Signature=" + signature;

        HttpHeaders h = new HttpHeaders();
        h.setContentType(MediaType.APPLICATION_JSON);
        h.setAccept(List.of(MediaType.APPLICATION_JSON));
        h.set("Host", host);
        h.set("X-Date", time);
        h.set("X-Content-SHA256", payloadHash);
        h.set("Authorization", authorization);
        return h;
    }

    private static String extractHost(String baseUrl) {
        try {
            URI u = URI.create(normalizeBaseUrl(baseUrl));
            String h = u.getHost();
            if (h == null) return "mercury.volcengineapi.com";
            if (u.getPort() > 0) return h + ":" + u.getPort();
            return h;
        } catch (Exception ex) {
            return "mercury.volcengineapi.com";
        }
    }

    private static String canonicalQueryString(String qs) {
        if (qs == null || qs.isBlank()) return "";
        String[] pairs = qs.split("&");
        TreeMap<String, String> sorted = new TreeMap<>();
        for (String p : pairs) {
            int eq = p.indexOf('=');
            String k = eq > 0 ? p.substring(0, eq) : p;
            String v = eq > 0 ? p.substring(eq + 1) : "";
            sorted.put(urlEncode(k), urlEncode(v));
        }
        StringBuilder sb = new StringBuilder();
        boolean first = true;
        for (Map.Entry<String, String> e : sorted.entrySet()) {
            if (!first) sb.append("&");
            sb.append(e.getKey()).append("=").append(e.getValue());
            first = false;
        }
        return sb.toString();
    }

    private static String urlEncode(String s) {
        return URLEncoder.encode(s, StandardCharsets.UTF_8)
                .replace("+", "%20")
                .replace("*", "%2A")
                .replace("%7E", "~");
    }

    private static String sha256Hex(String s) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        byte[] d = md.digest(s.getBytes(StandardCharsets.UTF_8));
        return bytesToHex(d);
    }

    private static byte[] hmacSha256(byte[] key, String data) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(key, "HmacSHA256"));
        return mac.doFinal(data.getBytes(StandardCharsets.UTF_8));
    }

    private static String bytesToHex(byte[] bytes) {
        StringBuilder sb = new StringBuilder(bytes.length * 2);
        for (byte b : bytes) sb.append(String.format("%02x", b));
        return sb.toString();
    }
}
