package com.back.shared.util;

import com.back.shared.enums.KeyStrategyEnum;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.concurrent.ThreadLocalRandom;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.ConcurrentHashMap;
import java.util.Map;

/**
 * 多 Key 选择器
 *
 * <p>支持 RANDOM / POLLING 两种策略
 */
@Slf4j
@Component
public class KeySelector {

    /** 轮询游标缓存：key=serviceId */
    private final Map<Long, AtomicInteger> pollingCursors = new ConcurrentHashMap<>();

    /**
     * 从启用的 Key 列表中选一个
     *
     * @param enabledKeys 启用的 Key（不应为空，调用方先校验）
     * @param strategy    RANDOM / POLLING
     * @param serviceId   渠道 ID（用于 POLLING 游标）
     * @return 选中的 ModelKey（或第 1 个兜底）
     */
    public <T> T select(List<T> enabledKeys, KeyStrategyEnum strategy, Long serviceId) {
        if (enabledKeys == null || enabledKeys.isEmpty()) {
            return null;
        }
        if (enabledKeys.size() == 1) {
            return enabledKeys.get(0);
        }
        if (strategy == null) strategy = KeyStrategyEnum.POLLING;
        return switch (strategy) {
            case RANDOM -> randomSelect(enabledKeys);
            case POLLING -> pollingSelect(enabledKeys, serviceId);
        };
    }

    private <T> T randomSelect(List<T> keys) {
        int idx = ThreadLocalRandom.current().nextInt(keys.size());
        return keys.get(idx);
    }

    private <T> T pollingSelect(List<T> keys, Long serviceId) {
        AtomicInteger cursor = pollingCursors.computeIfAbsent(serviceId, k -> new AtomicInteger(0));
        int i = cursor.getAndUpdate(v -> (v + 1) % keys.size());
        return keys.get(i);
    }

    /**
     * 重置某渠道的轮询游标（渠道配置变更后调用）
     */
    public void resetCursor(Long serviceId) {
        if (serviceId != null) {
            pollingCursors.remove(serviceId);
        }
    }
}
