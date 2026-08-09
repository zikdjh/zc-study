package com.back.search.application;

import com.back.search.domain.model.SearchRequest;
import com.back.search.domain.model.SearchResponse;
import com.back.search.domain.model.SearchResultItem;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.stream.Collectors;

/**
 * 搜索结果交叉验证 & 聚合服务
 *
 * <p>防幻觉核心逻辑：
 *   1. 至少 2 个引擎独立搜索同一 query
 *   2. 结果按 URL + 标题相似度 聚类去重
 *   3. 对每个聚类，计算 agreeEngineCount（同意该条目的引擎数）
 *   4. 过滤：agreeEngineCount ≥ crossValidateMinAgreeCount
 *   5. 综合打分：score × agreeEngineCount × crossSimilarity
 *
 * <p>文本相似度：使用 Jaccard + 简化的字符 n-gram Jaccard（不引入额外依赖，避免向量模型调用）
 */
@Slf4j
@Service
public class CrossValidationService {

    /** 默认最少同意引擎数（全局配置缺失时兜底） */
    public static final int DEFAULT_MIN_AGREE = 2;

    /** 默认相似度阈值（0-1），≥ 该值视为"同一结果" */
    public static final double DEFAULT_COSINE_THRESHOLD = 0.55;

    /**
     * 交叉验证并聚合多个引擎的搜索响应
     *
     * @param request    原始搜索请求（用于 topK 截断）
     * @param responses  多个引擎独立返回的响应（仅使用 success=true 的）
     * @param minAgree   最少同意引擎数（全局配置 crossValidateMinAgreeCount）
     * @param simThr     相似度阈值（全局配置 crossValidateCosineThreshold）
     * @return 聚合后的单响应（crossValidated=true，items 已排序）
     */
    public SearchResponse merge(SearchRequest request,
                                List<SearchResponse> responses,
                                Integer minAgree,
                                Double simThr) {
        int minAgreeFinal = minAgree == null || minAgree < 1 ? DEFAULT_MIN_AGREE : minAgree;
        double thr = simThr == null ? DEFAULT_COSINE_THRESHOLD : simThr;

        // 收集成功响应
        List<SearchResponse> successResp = responses == null ? Collections.emptyList()
                : responses.stream().filter(r -> r.getSuccess() != null && r.getSuccess()).toList();
        List<String> engines = successResp.stream().map(SearchResponse::getEngineCode).distinct().toList();

        // 展平所有条目，带上所属 engineCode
        List<SearchResultItem> all = new ArrayList<>();
        for (SearchResponse r : successResp) {
            if (r.getItems() != null) all.addAll(r.getItems());
        }

        if (all.isEmpty()) {
            SearchResponse empty = SearchResponse.ok(request, "CROSS_VALIDATED", Collections.emptyList());
            empty.setCrossValidated(true);
            empty.setCrossEngines(engines);
            return empty;
        }

        // 聚类（基于 URL + 标题 Jaccard）
        List<Cluster> clusters = cluster(all, thr);

        // 对每个聚类计算同意引擎数 & 综合得分
        List<SearchResultItem> merged = new ArrayList<>();
        for (Cluster c : clusters) {
            SearchResultItem rep = c.representative();

            // 计算交叉相似度（该类中心与其他引擎中心的最大相似度）
            double crossSim = crossSimilarity(c, all);
            rep.setCrossSimilarity(crossSim);

            // 同意引擎数：不同 engineCode 的数量
            Set<String> engCodes = new HashSet<>();
            for (SearchResultItem it : c.items) {
                if (it.getEngineCode() != null) engCodes.add(it.getEngineCode());
            }
            int agreeCount = engCodes.size();
            rep.setAgreeEngineCount(agreeCount);

            // 过滤：引擎数不足 minAgree 丢弃
            if (agreeCount < minAgreeFinal) {
                continue;
            }

            // 综合得分：score（平均）* agreeCount 系数 * crossSimilarity 系数
            double avgScore = c.items.stream()
                    .mapToDouble(i -> i.getScore() == null ? 50.0 : i.getScore())
                    .average().orElse(50.0);
            double agreeFactor = 1.0 + (agreeCount - 1) * 0.15; // 每多 1 个引擎 +15%
            double simFactor = 0.6 + 0.4 * crossSim; // crossSim 越高越好
            double finalScore = Math.max(0.0, Math.min(100.0, avgScore * agreeFactor * simFactor));
            rep.setScore(finalScore);

            // rank 稍后重新排
            rep.setRank(null);
            merged.add(rep);
        }

        // 按综合得分降序，然后 agreeCount 降序
        merged.sort((a, b) -> {
            int s = Double.compare(b.getScore() == null ? 0 : b.getScore(),
                    a.getScore() == null ? 0 : a.getScore());
            if (s != 0) return s;
            int ac = Integer.compare(b.getAgreeEngineCount() == null ? 0 : b.getAgreeEngineCount(),
                    a.getAgreeEngineCount() == null ? 0 : a.getAgreeEngineCount());
            if (ac != 0) return ac;
            return 0;
        });

        // 截断 topK + 重新打 rank
        int topK = request.getTopK() != null && request.getTopK() > 0 ? request.getTopK() : 10;
        if (merged.size() > topK) merged = new ArrayList<>(merged.subList(0, topK));
        for (int i = 0; i < merged.size(); i++) merged.get(i).setRank(i + 1);

        SearchResponse resp = SearchResponse.ok(request, "CROSS_VALIDATED", merged);
        resp.setCrossValidated(true);
        resp.setCrossEngines(engines);

        // 估算总结果数：取各引擎的最大值
        Long maxTotal = successResp.stream()
                .map(SearchResponse::getTotalCount)
                .filter(Objects::nonNull)
                .max(Comparator.naturalOrder())
                .orElse(null);
        resp.setTotalCount(maxTotal);

        log.info("[CrossValidate] query={}, engines={}, minAgree={}, entries in={}, clusters kept={}/{}",
                truncate(request.getQuery()), engines, minAgreeFinal,
                all.size(), merged.size(), clusters.size());
        return resp;
    }

    // ============================================================
    // 内部：聚类（贪心，避免 O(n^2)）
    // ============================================================

    private List<Cluster> cluster(List<SearchResultItem> items, double thr) {
        List<Cluster> clusters = new ArrayList<>();
        // 先按 URL hash 快速分组（同 URL 一定同类）
        Map<String, List<SearchResultItem>> byRawId = items.stream()
                .filter(i -> i.getRawId() != null)
                .collect(Collectors.groupingBy(SearchResultItem::getRawId));
        for (List<SearchResultItem> grp : byRawId.values()) {
            if (!grp.isEmpty()) {
                clusters.add(new Cluster(new ArrayList<>(grp)));
            }
        }
        // 剩余没有 rawId 的，按标题 + snippet 聚类
        List<SearchResultItem> remain = items.stream()
                .filter(i -> i.getRawId() == null)
                .toList();
        outer:
        for (SearchResultItem it : remain) {
            for (Cluster c : clusters) {
                double sim = similarity(it, c.representative());
                if (sim >= thr) {
                    c.items.add(it);
                    continue outer;
                }
            }
            Cluster nc = new Cluster(new ArrayList<>());
            nc.items.add(it);
            clusters.add(nc);
        }

        // 对不同 rawId 但实际高度相似的类再合并（二次检查）
        return mergeSimilarClusters(clusters, thr);
    }

    private List<Cluster> mergeSimilarClusters(List<Cluster> clusters, double thr) {
        if (clusters.size() <= 1) return clusters;
        List<Cluster> result = new ArrayList<>();
        boolean[] merged = new boolean[clusters.size()];
        for (int i = 0; i < clusters.size(); i++) {
            if (merged[i]) continue;
            Cluster a = clusters.get(i);
            for (int j = i + 1; j < clusters.size(); j++) {
                if (merged[j]) continue;
                Cluster b = clusters.get(j);
                double sim = similarity(a.representative(), b.representative());
                if (sim >= thr) {
                    a.items.addAll(b.items);
                    merged[j] = true;
                }
            }
            result.add(a);
        }
        return result;
    }

    private double crossSimilarity(Cluster c, List<SearchResultItem> all) {
        // 与其他非本类的最高相似度
        double maxSim = 0.0;
        SearchResultItem rep = c.representative();
        for (SearchResultItem it : all) {
            if (c.items.contains(it)) continue;
            double s = similarity(rep, it);
            if (s > maxSim) maxSim = s;
        }
        return Math.max(0.0, Math.min(1.0, maxSim));
    }

    // ============================================================
    // 内部：相似度 & 记录
    // ============================================================

    /**
     * 两个搜索结果的相似度：
     *   - URL 同 rawId → 1.0
     *   - 否则：标题 3-gram Jaccard × 0.5 + snippet 5-shingle Jaccard × 0.5
     */
    double similarity(SearchResultItem a, SearchResultItem b) {
        if (a == null || b == null) return 0.0;
        if (a.getRawId() != null && a.getRawId().equals(b.getRawId())) return 1.0;

        String aTitle = a.getTitle() == null ? "" : a.getTitle();
        String bTitle = b.getTitle() == null ? "" : b.getTitle();
        double titleSim = jaccard(ngrams(aTitle, 3), ngrams(bTitle, 3));

        String aSnip = a.getSnippet() == null ? "" : a.getSnippet();
        String bSnip = b.getSnippet() == null ? "" : b.getSnippet();
        // snippet 较长，用前 120 字
        if (aSnip.length() > 120) aSnip = aSnip.substring(0, 120);
        if (bSnip.length() > 120) bSnip = bSnip.substring(0, 120);
        double snipSim = jaccard(ngrams(aSnip, 5), ngrams(bSnip, 5));

        double w1 = aTitle.isBlank() || bTitle.isBlank() ? 0.0 : 0.5;
        double w2 = aSnip.isBlank() || bSnip.isBlank() ? 0.0 : 0.5;
        double total = w1 + w2;
        if (total <= 0) return 0.0;
        return (w1 * titleSim + w2 * snipSim) / total;
    }

    static Set<String> ngrams(String s, int n) {
        Set<String> set = new HashSet<>();
        if (s == null) return set;
        // 全角/半角空格统一去除
        String text = s.toLowerCase(Locale.ROOT).replaceAll("\\s+", "");
        if (text.isEmpty()) return set;
        if (text.length() <= n) {
            set.add(text);
            return set;
        }
        for (int i = 0; i <= text.length() - n; i++) {
            set.add(text.substring(i, i + n));
        }
        return set;
    }

    static double jaccard(Set<String> a, Set<String> b) {
        if (a == null || b == null || a.isEmpty() || b.isEmpty()) return 0.0;
        int inter = 0;
        Set<String> smaller = a.size() <= b.size() ? a : b;
        Set<String> larger = a.size() <= b.size() ? b : a;
        for (String s : smaller) {
            if (larger.contains(s)) inter++;
        }
        int union = a.size() + b.size() - inter;
        return union == 0 ? 0.0 : (double) inter / union;
    }

    private static String truncate(String s) {
        if (s == null) return "";
        return s.length() <= 30 ? s : s.substring(0, 30) + "...";
    }

    /** 临时 MD5（用于 URL 哈希） */
    @SuppressWarnings("unused")
    private static String md5(String s) {
        try {
            byte[] d = java.security.MessageDigest.getInstance("MD5")
                    .digest(s.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : d) sb.append(String.format("%02x", b));
            return sb.toString();
        } catch (Exception ex) {
            return String.valueOf(s.hashCode());
        }
    }

    // ---------- 内部数据类 ----------

    private static class Cluster {
        final List<SearchResultItem> items;

        Cluster(List<SearchResultItem> items) {
            this.items = items;
        }

        /** 代表元：选得分最高的那个 */
        SearchResultItem representative() {
            if (items.size() == 1) return items.get(0);
            SearchResultItem best = items.get(0);
            double bestScore = best.getScore() == null ? 0 : best.getScore();
            for (int i = 1; i < items.size(); i++) {
                SearchResultItem it = items.get(i);
                double s = it.getScore() == null ? 0 : it.getScore();
                if (s > bestScore) {
                    best = it;
                    bestScore = s;
                }
            }
            return best;
        }
    }
}
