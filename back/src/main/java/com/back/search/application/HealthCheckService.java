package com.back.search.application;

import com.back.shared.enums.HealthCheckResultEnum;
import com.back.shared.enums.ServiceStatusEnum;
import com.back.shared.util.CryptoUtil;
import com.back.config.properties.HealthProperties;
import com.back.interfaces.admin.search.dto.ChannelTestResult;
import com.back.interfaces.admin.search.dto.SearchTestResultItem;
import com.back.search.domain.model.ChannelHealth;
import com.back.search.domain.model.ModelKey;
import com.back.search.domain.model.ModelService;
import com.back.search.infrastructure.persistence.repository.ChannelHealthRepository;
import com.back.search.infrastructure.persistence.repository.ModelKeyRepository;
import com.back.search.infrastructure.persistence.repository.ModelServiceRepository;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestClient;

import java.time.OffsetDateTime;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * 渠道健康检测服务
 *
 * <p>项目硬约束：
 * <ul>
 *   <li>每 10 分钟并行检测（并发度 5），连续 3 次失败触发自动禁用</li>
 *   <li>Search 使用用户提供的关键词并限制为 num=1，避免消耗过多配额</li>
 *   <li>健康数据写入独立 t_channel_health 表，不与主表耦合</li>
 * </ul>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class HealthCheckService {

    private static final String SCHEDULED_TEST_QUERY = "人工智能";
    private static final int MAX_TEST_QUERY_LENGTH = 100;

    private final ModelServiceRepository modelServiceRepo;
    private final ModelKeyRepository modelKeyRepo;
    private final ChannelHealthRepository healthRepo;
    private final ChannelBanService banService;
    private final HealthProperties healthProps;
    private final CryptoUtil cryptoUtil;

    private final RestClient restClient = RestClient.create();
    private final ObjectMapper objectMapper = new ObjectMapper();

    // 批量任务内存存储（生产建议落 DB t_test_task，此处简化）
    private final Map<String, BatchTaskState> batchTasks = new ConcurrentHashMap<>();

    // ============================================================
    // 定时任务（每 10 分钟）
    // ============================================================

    @Scheduled(fixedDelayString = "${app.health.interval-minutes:10}m", initialDelay = 60_000L)
    public void scheduledCheck() {
        Boolean enabled = healthProps.getCheckEnabled();
        if (enabled == null || !enabled) {
            log.debug("[HealthCheck] 定时检测未启用 (app.health.check-enabled=false)");
            return;
        }
        int concurrency = Optional.ofNullable(healthProps.getConcurrency()).orElse(5);
        log.info("[HealthCheck] 启动定时健康检测，并发度={}", concurrency);

        List<ModelService> targets = modelServiceRepo.findAutoCheckCandidates();
        if (targets.isEmpty()) {
            log.info("[HealthCheck] 无可检测渠道");
            return;
        }
        ExecutorService pool = Executors.newFixedThreadPool(concurrency);
        try {
            List<Future<?>> futures = new ArrayList<>();
            for (ModelService ms : targets) {
                futures.add(pool.submit(() -> {
                    try {
                        testChannelInternal(ms, "SCHEDULED", SCHEDULED_TEST_QUERY);
                    } catch (Exception ex) {
                        log.warn("[HealthCheck] 渠道 {} 检测异常：{}", ms.getServiceCode(), ex.getMessage());
                    }
                }));
            }
            for (Future<?> f : futures) {
                try { f.get(30, TimeUnit.SECONDS); } catch (Exception ignored) {}
            }
        } finally {
            pool.shutdownNow();
        }
        log.info("[HealthCheck] 定时检测完成，处理渠道数={}", targets.size());
    }

    // ============================================================
    // 单渠道手动测试（管理端）
    // ============================================================

    public ChannelTestResult testSingle(Long serviceId, String query) {
        String testQuery = requireTestQuery(query);
        ModelService ms = modelServiceRepo.findById(serviceId).orElse(null);
        if (ms == null) {
            ChannelTestResult response = ChannelTestResult.fail("UNKNOWN", "未知渠道",
                    HealthCheckResultEnum.FAIL_UNKNOWN, "渠道不存在");
            response.setQuery(testQuery);
            return response;
        }
        return testChannelInternal(ms, "MANUAL", testQuery);
    }

    // ============================================================
    // 批量测试任务（管理端）
    // ============================================================

    public String submitBatch(List<Long> serviceIds, int concurrency, String query) {
        String testQuery = requireTestQuery(query);
        String taskId = "T" + System.currentTimeMillis();
        List<ModelService> services = serviceIds == null || serviceIds.isEmpty()
                ? modelServiceRepo.findByServiceGroup("SEARCH")
                : serviceIds.stream()
                        .map(id -> modelServiceRepo.findById(id).orElse(null))
                        .filter(Objects::nonNull)
                        .toList();
        BatchTaskState state = new BatchTaskState();
        state.total = services.size();
        state.completed = new AtomicInteger(0);
        state.success = new AtomicInteger(0);
        state.fail = new AtomicInteger(0);
        state.results = Collections.synchronizedList(new ArrayList<>());
        state.status = "RUNNING";
        state.createdAt = System.currentTimeMillis();
        batchTasks.put(taskId, state);

        int poolSize = Math.max(1, Math.min(concurrency, 16));
        ExecutorService pool = Executors.newFixedThreadPool(poolSize);
        for (ModelService ms : services) {
            pool.submit(() -> {
                try {
                    ChannelTestResult r = testChannelInternal(ms, "BATCH", testQuery);
                    state.results.add(r);
                    state.completed.incrementAndGet();
                    if (r.getResult() != null && r.getResult().isSuccess()) {
                        state.success.incrementAndGet();
                    } else {
                        state.fail.incrementAndGet();
                    }
                } catch (Exception ex) {
                    ChannelTestResult failed = ChannelTestResult.fail(
                            ms.getServiceCode(), ms.getServiceName(),
                            HealthCheckResultEnum.FAIL_UNKNOWN, ex.getMessage());
                    failed.setQuery(testQuery);
                    state.results.add(failed);
                    state.completed.incrementAndGet();
                    state.fail.incrementAndGet();
                }
                if (state.completed.get() >= state.total) {
                    state.status = "COMPLETED";
                }
            });
        }
        pool.shutdown();
        log.info("[HealthCheck] 批量测试提交 taskId={}, 总数={}, 并发度={}", taskId, services.size(), poolSize);
        return taskId;
    }

    public BatchTaskState getBatchProgress(String taskId) {
        return batchTasks.get(taskId);
    }

    // ============================================================
    // internal - 实际测试逻辑
    // ============================================================

    private ChannelTestResult testChannelInternal(ModelService ms, String checkType, String query) {
        long start = System.currentTimeMillis();
        HealthCheckResultEnum result = HealthCheckResultEnum.FAIL_UNKNOWN;
        String message = null;
        Integer httpStatus = null;
        Long usedKeyId = -1L;
        int threshold = Optional.ofNullable(healthProps.getFailThreshold()).orElse(3);
        int testNum = Optional.ofNullable(healthProps.getSearchTestNum()).orElse(1);
        SearchProbe probe = null;

        try {
            List<ModelKey> keys = modelKeyRepo.findByServiceIdAndKeyStatus(
                    ms.getId(), ServiceStatusEnum.ENABLED.getCode());
            if (keys.isEmpty() && needApiKey(ms.getProtocol())) {
                ChannelTestResult response = recordAndReturn(ms, checkType, HealthCheckResultEnum.FAIL_AUTH,
                        "无可用的启用 API Key", null, -1L, start);
                response.setQuery(query);
                return response;
            }
            if (!keys.isEmpty()) {
                ModelKey k = keys.get(0);
                usedKeyId = k.getId();
            }
            // Search 用 num=1 的真实检索请求，响应中必须至少有一条可解析结果。
            Map<String, Object> body = buildMinimalRequest(ms.getProtocol(), query, testNum);
            RestClient.RequestHeadersSpec<?> spec = buildRequestSpec(ms, body, keys.isEmpty() ? null : keys.get(0));
            RestClient.ResponseSpec resp = spec.retrieve();
            String raw = resp.toEntity(String.class).getBody();
            httpStatus = 200;
            if (raw == null || raw.isBlank()) {
                result = HealthCheckResultEnum.FAIL_PROTOCOL;
                message = "响应体为空";
            } else {
                probe = parseSearchResults(ms.getProtocol(), raw);
                if (probe.resultCount() == 0) {
                    result = HealthCheckResultEnum.FAIL_PROTOCOL;
                    message = "检索未返回结果";
                } else {
                    result = HealthCheckResultEnum.SUCCESS;
                    message = "检索成功，关键词“" + query + "”返回 " + probe.resultCount() + " 条结果";
                    if (!probe.sampleTitles().isEmpty()) {
                        message += "；示例：" + String.join("；", probe.sampleTitles());
                    }
                }
            }
        } catch (com.fasterxml.jackson.core.JsonProcessingException ex) {
            result = HealthCheckResultEnum.FAIL_PROTOCOL;
            message = "搜索结果 JSON 解析失败：" + ex.getOriginalMessage();
        } catch (IllegalArgumentException ex) {
            result = HealthCheckResultEnum.FAIL_PROTOCOL;
            message = ex.getMessage();
        } catch (Exception ex) {
            Object[] classified = classifyException(ex);
            result = (HealthCheckResultEnum) classified[0];
            message = classified[1] != null ? (String) classified[1] : ex.getMessage();
            httpStatus = classified[2] instanceof Integer ? (Integer) classified[2] : null;
        }
        long latency = System.currentTimeMillis() - start;
        ChannelTestResult tr = ChannelTestResult.fail(
                ms.getServiceCode(), ms.getServiceName(), result, message);
        tr.setLatencyMs(latency);
        tr.setTestedAt(OffsetDateTime.now());
        tr.setQuery(query);
        if (result.isSuccess() && probe != null) {
            tr.setResultCount(probe.resultCount());
            tr.setSampleTitles(probe.sampleTitles());
            tr.setResults(probe.results());
        }
        if (result.isSuccess()) tr.setResult(HealthCheckResultEnum.SUCCESS);

        // 写入健康历史表
        saveHealth(ms, checkType, result, latency, httpStatus, message, usedKeyId);

        // 触发 banService 逻辑
        final Long keyIdFinal = usedKeyId;
        if (result.isSuccess()) {
            banService.onSuccess(ms.getId(), keyIdFinal == -1 ? null : keyIdFinal);
        } else {
            int failCount = incrementAndGetFailCount(ms, keyIdFinal);
            banService.onFailure(ms.getId(), keyIdFinal == -1 ? null : keyIdFinal, failCount, threshold);
        }
        return tr;
    }

    private ChannelTestResult recordAndReturn(ModelService ms, String checkType,
                                              HealthCheckResultEnum result, String msg,
                                              Integer httpStatus, Long keyId, long startNanos) {
        long latency = System.currentTimeMillis() - startNanos;
        saveHealth(ms, checkType, result, latency, httpStatus, msg, keyId);
        ChannelTestResult tr = ChannelTestResult.fail(ms.getServiceCode(), ms.getServiceName(), result, msg);
        tr.setLatencyMs(latency);
        return tr;
    }

    @Transactional
    protected void saveHealth(ModelService ms, String checkType, HealthCheckResultEnum result,
                              Long latencyMs, Integer httpStatus, String message, Long usedKeyId) {
        ChannelHealth h = new ChannelHealth();
        h.setServiceId(ms.getId());
        h.setServiceCode(ms.getServiceCode());
        h.setCheckType(checkType);
        h.setCheckResult(result.getCode());
        h.setLatencyMs(latencyMs);
        h.setHttpStatus(httpStatus);
        h.setMessage(message == null ? null :
                (message.length() > 500 ? message.substring(0, 500) : message));
        h.setUsedKeyId(usedKeyId);
        h.setCheckedAt(OffsetDateTime.now());
        healthRepo.save(h);
    }

    private int incrementAndGetFailCount(ModelService ms, Long keyId) {
        if (keyId != null && keyId != -1L) {
            Optional<ModelKey> mk = modelKeyRepo.findById(keyId);
            if (mk.isPresent()) {
                int next = (mk.get().getFailCount() == null ? 0 : mk.get().getFailCount()) + 1;
                mk.get().setFailCount(next);
                modelKeyRepo.save(mk.get());
                return next;
            }
        }
        return 1;
    }

    private boolean needApiKey(String protocol) {
        if (protocol == null) return true;
        // Doubao 通过 AK/SK V4 签名鉴权，不走 Bearer Key；但本实现也在 extraConfig
        return true;
    }

    private Map<String, Object> buildMinimalRequest(String protocol, String query, int num) {
        Map<String, Object> body = new LinkedHashMap<>();
        switch (protocol.toUpperCase(Locale.ROOT)) {
            case "ANYSEARCH" -> {
                body.put("query", query);
                body.put("max_results", num);
                body.put("format", "json");
            }
            case "DOUBAO" -> {
                body.put("Query", query);
                body.put("Count", num);
                body.put("SearchType", "web");
            }
            case "TAVILY" -> {
                body.put("query", query);
                body.put("max_results", num);
                body.put("search_depth", "basic");
            }
            default -> {
                body.put("query", query);
                body.put("num", num);
            }
        }
        return body;
    }

    private String requireTestQuery(String query) {
        String normalized = query == null ? "" : query.trim();
        if (normalized.isEmpty()) {
            throw new IllegalArgumentException("测试关键词不能为空");
        }
        if (normalized.length() > MAX_TEST_QUERY_LENGTH) {
            throw new IllegalArgumentException("测试关键词不能超过" + MAX_TEST_QUERY_LENGTH + "个字符");
        }
        return normalized;
    }

    private SearchProbe parseSearchResults(String protocol, String raw) throws Exception {
        JsonNode root = objectMapper.readTree(raw);
        JsonNode results = switch (String.valueOf(protocol).toUpperCase(Locale.ROOT)) {
            case "ANYSEARCH" -> firstArray(root, new String[]{"data", "results"}, new String[]{"results"}, new String[]{"data"});
            case "DOUBAO" -> firstArray(root, new String[]{"Result", "WebResults"}, new String[]{"Result", "Items"}, new String[]{"data", "results"}, new String[]{"Result", "WebPages"}, new String[]{"Items"}, new String[]{"results"}, new String[]{"items"}, new String[]{"data"});
            case "TAVILY" -> firstArray(root, new String[]{"results"}, new String[]{"data", "results"});
            default -> firstArray(root, new String[]{"results"}, new String[]{"data", "results"}, new String[]{"items"}, new String[]{"data"});
        };
        if (results == null) {
            return new SearchProbe(0, List.of(), List.of());
        }
        List<String> titles = new ArrayList<>(3);
        List<SearchTestResultItem> items = new ArrayList<>(results.size());
        int rank = 1;
        for (JsonNode item : results) {
            String title = firstText(item, "title", "Title", "name");
            if (!title.isBlank()) titles.add(title.length() > 80 ? title.substring(0, 80) + "..." : title);
            SearchTestResultItem resultItem = new SearchTestResultItem();
            resultItem.setRank(rank++);
            resultItem.setTitle(title);
            resultItem.setUrl(firstText(item, "url", "Url", "link", "Link"));
            resultItem.setSource(firstText(item, "source", "Source", "siteName", "site_name", "SiteName"));
            resultItem.setSnippet(firstText(item, "snippet", "Snippet", "summary", "Summary", "content", "Content", "abstract", "Abstract"));
            resultItem.setFullContent(firstText(item, "fullContent", "full_content", "raw_content", "content", "Content"));
            resultItem.setPublishedAt(firstText(item, "publishedAt", "published_at", "published_date", "datePublished", "date"));
            resultItem.setAuthor(firstText(item, "author", "Author"));
            JsonNode score = firstNode(item, "score", "Score", "relevance", "Relevance");
            if (score != null && score.isNumber()) resultItem.setScore(score.asDouble());
            items.add(resultItem);
        }
        return new SearchProbe(results.size(), titles.subList(0, Math.min(3, titles.size())), items);
    }

    private JsonNode firstArray(JsonNode root, String[]... paths) {
        for (String[] path : paths) {
            JsonNode current = root;
            for (String field : path) {
                current = current == null ? null : current.get(field);
            }
            if (current != null && current.isArray()) return current;
        }
        return null;
    }

    private String firstText(JsonNode item, String... fields) {
        for (String field : fields) {
            JsonNode value = item.get(field);
            if (value != null && value.isTextual() && !value.asText().isBlank()) return value.asText();
        }
        return "";
    }

    private JsonNode firstNode(JsonNode item, String... fields) {
        for (String field : fields) {
            JsonNode value = item.get(field);
            if (value != null && !value.isNull()) return value;
        }
        return null;
    }

    private record SearchProbe(int resultCount, List<String> sampleTitles,
                               List<SearchTestResultItem> results) {}

    private RestClient.RequestHeadersSpec<?> buildRequestSpec(ModelService ms, Map<String, Object> body, ModelKey key) {
        String baseUrl = ms.getBaseUrl() == null ? "" : ms.getBaseUrl();
        String endpoint = switch (String.valueOf(ms.getProtocol()).toUpperCase(Locale.ROOT)) {
            case "ANYSEARCH" -> "/v1/search";
            case "DOUBAO" -> "/search_api/web_search";
            default -> "/search";
        };
        String url = baseUrl.endsWith("/") ? baseUrl.substring(0, baseUrl.length() - 1) + endpoint
                : baseUrl + endpoint;
        RestClient.RequestBodySpec spec = restClient.post().uri(url);
        if (key != null) {
            spec.header("Authorization", "Bearer " + cryptoUtil.decrypt(key.getApiKeyCipher()));
        }
        spec.contentType(org.springframework.http.MediaType.APPLICATION_JSON);
        spec.body(body);
        return spec;
    }

    private Object[] classifyException(Exception ex) {
        String msg = ex.getMessage() == null ? "" : ex.getMessage();
        if (msg.contains("401") || msg.contains("403") || msg.contains("Unauthorized") || msg.contains("Forbidden")) {
            return new Object[]{HealthCheckResultEnum.FAIL_AUTH, "鉴权失败：" + msg, containsHttpStatus(msg)};
        }
        if (msg.contains("429") || msg.contains("quota") || msg.contains("Too Many Requests")) {
            return new Object[]{HealthCheckResultEnum.FAIL_QUOTA, "配额耗尽：" + msg, 429};
        }
        if (msg.contains("timed out") || msg.contains("timeout") || msg.contains("Read timed out")) {
            return new Object[]{HealthCheckResultEnum.FAIL_TIMEOUT, "请求超时：" + msg, null};
        }
        if (msg.contains("Connection refused") || msg.contains("UnknownHost") || msg.contains("Network")) {
            return new Object[]{HealthCheckResultEnum.FAIL_NETWORK, "网络错误：" + msg, null};
        }
        if (msg.contains("JSON") || msg.contains("parse") || msg.contains("Cannot deserialize")) {
            return new Object[]{HealthCheckResultEnum.FAIL_PROTOCOL, "协议解析错误：" + msg, null};
        }
        return new Object[]{HealthCheckResultEnum.FAIL_UNKNOWN, msg, null};
    }

    private Integer containsHttpStatus(String msg) {
        for (String code : new String[]{"401", "403", "429", "500", "502", "503", "504"}) {
            if (msg.contains(code)) {
                try { return Integer.parseInt(code); } catch (NumberFormatException ignored) {}
            }
        }
        return null;
    }

    // ============================================================
    // 批量任务状态
    // ============================================================

    public static class BatchTaskState {
        public String status; // PENDING / RUNNING / COMPLETED
        public int total;
        public AtomicInteger completed;
        public AtomicInteger success;
        public AtomicInteger fail;
        public List<ChannelTestResult> results;
        public long createdAt;
    }
}
