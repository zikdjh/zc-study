package com.back.shared.util;

import com.back.shared.constants.GatewayConstants;
import com.back.shared.enums.PriorityEnum;
import com.back.search.domain.model.SearchEngineConfig;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.*;
import java.util.concurrent.ThreadLocalRandom;

/**
 * 渠道选择器（搜索引擎通用选择算法）
 *
 * <p>算法：优先级分层 + 同层加权随机（+10 基础权重避免权重 0 永不命中）
 */
@Slf4j
@Component
public class ChannelSelector {

    /**
     * 选择一个搜索引擎渠道
     *
     * @param engines   已按优先级排序的启用引擎列表（通常来自 getEnabledEngines()）
     * @param preferred 可选：优先编码（如路由策略指定主引擎则直接取，不走加权）
     * @return 选中的引擎，列表为空则 null
     */
    public SearchEngineConfig selectOne(List<SearchEngineConfig> engines, String preferred) {
        if (engines == null || engines.isEmpty()) return null;

        // 如指定首选，且首选在启用列表中，直接返回
        if (preferred != null && !preferred.isBlank()) {
            String up = preferred.trim().toUpperCase(Locale.ROOT);
            for (SearchEngineConfig e : engines) {
                if (up.equalsIgnoreCase(e.getEngineCode())) {
                    return e;
                }
            }
        }

        // 按优先级分组（保留原顺序中的优先级层次）
        PriorityEnum currentTier = null;
        List<SearchEngineConfig> tierList = new ArrayList<>();
        for (SearchEngineConfig e : engines) {
            PriorityEnum pr = PriorityEnum.fromCode(e.getPriority());
            if (currentTier == null) {
                currentTier = pr;
                tierList.add(e);
            } else if (pr == currentTier) {
                tierList.add(e);
            } else {
                // 换下一层，先看本层是否可选中（非空权重）
                if (!tierList.isEmpty()) {
                    SearchEngineConfig picked = weightedRandom(tierList);
                    if (picked != null) return picked;
                }
                currentTier = pr;
                tierList.clear();
                tierList.add(e);
            }
        }
        // 最后一层
        if (!tierList.isEmpty()) {
            SearchEngineConfig picked = weightedRandom(tierList);
            if (picked != null) return picked;
        }

        // 兜底：返回第一个
        return engines.get(0);
    }

    private SearchEngineConfig weightedRandom(List<SearchEngineConfig> tier) {
        int total = 0;
        int[] offsets = new int[tier.size()];
        for (int i = 0; i < tier.size(); i++) {
            int w = (tier.get(i).getWeight() == null ? 0 : tier.get(i).getWeight())
                    + GatewayConstants.WEIGHT_BASE_OFFSET;
            total += w;
            offsets[i] = total;
        }
        if (total <= 0) return tier.get(0);
        int r = ThreadLocalRandom.current().nextInt(total);
        for (int i = 0; i < offsets.length; i++) {
            if (r < offsets[i]) return tier.get(i);
        }
        return tier.get(tier.size() - 1);
    }

    /**
     * 取某优先级层内的所有引擎
     */
    public List<SearchEngineConfig> filterByPriority(List<SearchEngineConfig> engines, PriorityEnum priority) {
        if (engines == null || engines.isEmpty()) return Collections.emptyList();
        String target = priority == null ? PriorityEnum.P0.getCode() : priority.getCode();
        return engines.stream()
                .filter(e -> target.equalsIgnoreCase(e.getPriority()))
                .toList();
    }
}
