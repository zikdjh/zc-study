package com.back.search.application;

import com.back.shared.enums.ServiceStatusEnum;
import com.back.search.domain.model.ModelKey;
import com.back.search.domain.model.ModelService;
import com.back.search.infrastructure.persistence.repository.ModelKeyRepository;
import com.back.search.infrastructure.persistence.repository.ModelServiceRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.Optional;

/**
 * 渠道自动禁用/恢复服务
 *
 * <p>规则（项目硬约束）：
 * <ul>
 *   <li>连续 N 次（默认 3 次）失败 → 异步禁用渠道状态 = DISABLED_AUTO</li>
 *   <li>单 Key 失败只禁用该 Key，不影响渠道其他 Key</li>
 *   <li>手动恢复：DISABLED_AUTO → ENABLED（调用方权限校验）</li>
 * </ul>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class ChannelBanService {

    private final ModelServiceRepository modelServiceRepo;
    private final ModelKeyRepository modelKeyRepo;

    /**
     * 记录一次失败，并判断是否触发自动禁用
     *
     * @param serviceId    渠道 ID
     * @param keyId        使用的 Key ID（无则 null）
     * @param failCount    当前该 key 累计失败数
     * @param threshold    阈值（建议从配置取 fail-threshold）
     */
    @Transactional
    public void onFailure(Long serviceId, Long keyId, int failCount, int threshold) {
        OffsetDateTime now = OffsetDateTime.now();
        // Key 级失败累加
        if (keyId != null) {
            Optional<ModelKey> mkOpt = modelKeyRepo.findById(keyId);
            if (mkOpt.isPresent()) {
                ModelKey mk = mkOpt.get();
                mk.setFailCount(failCount);
                mk.setLastFailAt(now);
                if (mk.getFailCount() >= threshold) {
                    if (ServiceStatusEnum.ENABLED.getCode().equals(mk.getKeyStatus())) {
                        mk.setKeyStatus(ServiceStatusEnum.DISABLED_AUTO.getCode());
                        log.warn("[ChannelBan] Key 自动禁用 keyId={}, serviceId={}, failCount={}",
                                keyId, serviceId, failCount);
                    }
                }
                modelKeyRepo.save(mk);
            }
        }

        // 渠道级：当所有启用 Key 都被禁用 → 自动禁用渠道
        Optional<ModelService> msOpt = modelServiceRepo.findById(serviceId);
        if (msOpt.isPresent() && Boolean.TRUE.equals(msOpt.get().getAutoBan())) {
            ModelService ms = msOpt.get();
            long enabledKeys = modelKeyRepo.countByServiceIdAndKeyStatus(
                    serviceId, ServiceStatusEnum.ENABLED.getCode());
            long totalKeys = modelKeyRepo.countByServiceId(serviceId);
            boolean trigger = (totalKeys > 0 && enabledKeys == 0);
            // 或者：渠道级 failCount 字段（此处用近似：查所有 Key 的最大失败数）
            List<ModelKey> keys = modelKeyRepo.findByServiceId(serviceId);
            int maxFc = keys.stream().mapToInt(k -> k.getFailCount() == null ? 0 : k.getFailCount()).max().orElse(0);
            if (maxFc >= threshold) trigger = true;

            if (trigger && ServiceStatusEnum.ENABLED.getCode().equals(ms.getStatus())) {
                ms.setStatus(ServiceStatusEnum.DISABLED_AUTO.getCode());
                modelServiceRepo.save(ms);
                log.warn("[ChannelBan] 渠道自动禁用 serviceId={}, code={}, maxFailCount={}, enabledKeys={}",
                        serviceId, ms.getServiceCode(), maxFc, enabledKeys);
            }
        }
    }

    /**
     * 记录一次成功，重置该 Key 的失败计数
     */
    @Transactional
    public void onSuccess(Long serviceId, Long keyId) {
        OffsetDateTime now = OffsetDateTime.now();
        if (keyId != null) {
            modelKeyRepo.findById(keyId).ifPresent(mk -> {
                mk.setFailCount(0);
                mk.setLastUsedAt(now);
                if (ServiceStatusEnum.DISABLED_AUTO.getCode().equals(mk.getKeyStatus())) {
                    // 成功即恢复自动禁用的 Key
                    mk.setKeyStatus(ServiceStatusEnum.ENABLED.getCode());
                    log.info("[ChannelBan] Key 自动恢复 keyId={}, serviceId={}", keyId, serviceId);
                }
                modelKeyRepo.save(mk);
            });
        }
        // 如果渠道是自动禁用且有可用 Key → 恢复渠道
        modelServiceRepo.findById(serviceId).ifPresent(ms -> {
            if (ServiceStatusEnum.DISABLED_AUTO.getCode().equals(ms.getStatus())) {
                long enabledKeys = modelKeyRepo.countByServiceIdAndKeyStatus(
                        serviceId, ServiceStatusEnum.ENABLED.getCode());
                if (enabledKeys > 0) {
                    ms.setStatus(ServiceStatusEnum.ENABLED.getCode());
                    modelServiceRepo.save(ms);
                    log.info("[ChannelBan] 渠道自动恢复 serviceId={}, code={}", serviceId, ms.getServiceCode());
                }
            }
        });
    }

    /**
     * 管理端手动恢复被自动禁用的渠道（权限校验在外层 Controller）
     */
    @Transactional
    public void manualResume(Long serviceId) {
        modelServiceRepo.findById(serviceId).ifPresent(ms -> {
            if (ServiceStatusEnum.DISABLED_AUTO.getCode().equals(ms.getStatus())
                    || ServiceStatusEnum.DISABLED_MANUAL.getCode().equals(ms.getStatus())) {
                ms.setStatus(ServiceStatusEnum.ENABLED.getCode());
                modelServiceRepo.save(ms);
                // 连带把渠道下自动禁用的 Key 也恢复
                List<ModelKey> keys = modelKeyRepo.findByServiceId(serviceId);
                for (ModelKey mk : keys) {
                    if (ServiceStatusEnum.DISABLED_AUTO.getCode().equals(mk.getKeyStatus())) {
                        mk.setKeyStatus(ServiceStatusEnum.ENABLED.getCode());
                        mk.setFailCount(0);
                    }
                }
                modelKeyRepo.saveAll(keys);
                log.info("[ChannelBan] 渠道手动恢复 serviceId={}, code={}", serviceId, ms.getServiceCode());
            }
        });
    }

    /**
     * 管理端手动禁用渠道
     */
    @Transactional
    public void manualDisable(Long serviceId) {
        modelServiceRepo.findById(serviceId).ifPresent(ms -> {
            if (ServiceStatusEnum.ENABLED.getCode().equals(ms.getStatus())) {
                ms.setStatus(ServiceStatusEnum.DISABLED_MANUAL.getCode());
                modelServiceRepo.save(ms);
                log.info("[ChannelBan] 渠道手动禁用 serviceId={}, code={}", serviceId, ms.getServiceCode());
            }
        });
    }
}
