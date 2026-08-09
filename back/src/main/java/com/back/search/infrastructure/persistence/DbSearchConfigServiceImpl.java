package com.back.search.infrastructure.persistence;

import com.back.shared.constants.GatewayConstants;
import com.back.shared.enums.KeyStrategyEnum;
import com.back.shared.enums.SearchRoutingStrategyEnum;
import com.back.shared.enums.ServiceStatusEnum;
import com.back.shared.exception.ChannelNotFoundException;
import com.back.shared.exception.ConfigException;
import com.back.shared.util.ChannelSelector;
import com.back.shared.util.CryptoUtil;
import com.back.shared.util.KeySelector;
import com.back.shared.web.PageResult;
import com.back.interfaces.admin.search.dto.*;
import com.back.search.domain.model.ChannelHealth;
import com.back.search.domain.model.ModelKey;
import com.back.search.domain.model.ModelService;
import com.back.search.domain.model.SearchGlobalConfig;
import com.back.search.infrastructure.persistence.repository.ChannelHealthRepository;
import com.back.search.infrastructure.persistence.repository.ModelKeyRepository;
import com.back.search.infrastructure.persistence.repository.ModelServiceRepository;
import com.back.search.infrastructure.persistence.repository.SearchGlobalConfigRepository;
import com.back.search.domain.port.SearchConfigService;
import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchGlobalSettings;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.OffsetDateTime;
import java.util.*;
import java.util.stream.Collectors;

/**
 * 搜索配置实现（读/写 数据字典 DB）
 *
 * <p>数据来源：
 * <ul>
 *   <li>搜索引擎列表：t_model_service WHERE service_group='SEARCH' + 关联 t_model_key</li>
 *   <li>全局配置：t_search_global_config 单例表</li>
 *   <li>健康记录：t_channel_health</li>
 * </ul>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class DbSearchConfigServiceImpl implements SearchConfigService {

    private final ModelServiceRepository modelServiceRepo;
    private final ModelKeyRepository modelKeyRepo;
    private final SearchGlobalConfigRepository globalConfigRepo;
    private final ChannelHealthRepository healthRepo;
    private final CryptoUtil cryptoUtil;
    private final KeySelector keySelector;
    private final ChannelSelector channelSelector;

    // ============================================================
    // 读接口（业务层/网关使用）
    // ============================================================

    @Override
    public SearchGlobalSettings getGlobalSettings() {
        SearchGlobalConfig cfg = globalConfigRepo.getSingleton();
        SearchGlobalSettings s = new SearchGlobalSettings();
        s.setRoutingStrategy(cfg.getRoutingStrategy());
        s.setPrimaryEngine(normalizePrimaryEngine(cfg.getPrimaryEngine()));
        s.setCrossValidateEnabled(cfg.getCrossValidateEnabled());
        s.setCrossValidateMinAgreeCount(cfg.getCrossValidateMinAgree());
        s.setCrossValidateCosineThreshold(cfg.getCrossValidateCosineThr());
        return s;
    }

    @Override
    public List<SearchEngineConfig> getEnabledEngines() {
        List<ModelService> services = modelServiceRepo.findEnabledSearchEngines();
        return services.stream()
                .map(this::toEngineConfig)
                .filter(e -> Boolean.TRUE.equals(e.getEnabled()))
                .collect(Collectors.toList());
    }

    @Override
    public Optional<SearchEngineConfig> getEngineByCode(String engineCode) {
        if (engineCode == null) return Optional.empty();
        String protocol = engineCode.trim().toUpperCase(Locale.ROOT);
        return modelServiceRepo.findEnabledSearchByProtocol(protocol)
                .map(this::toEngineConfig);
    }

    @Override
    public Optional<SearchEngineConfig> selectEngine(String preferred) {
        List<SearchEngineConfig> engines = getEnabledEngines();
        if (engines.isEmpty()) return Optional.empty();
        SearchGlobalSettings gs = getGlobalSettings();
        SearchRoutingStrategyEnum strategy = SearchRoutingStrategyEnum.fromCode(gs.getRoutingStrategy());
        String pickPreferred = switch (strategy) {
            case PRIMARY_ONLY -> gs.getPrimaryEngine();
            case AGENT_DIRECTED -> (preferred != null && !preferred.isBlank()) ? preferred : gs.getPrimaryEngine();
            default -> preferred; // ROUND_ROBIN / WEIGHTED 走 ChannelSelector 加权
        };
        return Optional.ofNullable(channelSelector.selectOne(engines, pickPreferred));
    }

    // ============================================================
    // 管理端 - 搜索引擎渠道 CRUD
    // ============================================================

    @Override
    public PageResult<SearchEngineDetailVO> pageEngines(int pageNum, int pageSize, String keyword, String status) {
        Pageable pageable = PageRequest.of(Math.max(0, pageNum - 1), Math.max(1, pageSize));
        Page<ModelService> page = modelServiceRepo.pageSearchEngines(keyword, status, pageable);
        List<SearchEngineDetailVO> content = page.getContent().stream()
                .map(this::toDetailVO)
                .toList();
        return PageResult.of(content, page.getTotalElements(), pageNum, pageSize);
    }

    @Override
    public Optional<SearchEngineDetailVO> getEngineDetail(Long id) {
        return modelServiceRepo.findById(id).map(this::toDetailVO);
    }

    @Override
    @Transactional
    public SearchEngineDetailVO saveEngine(SearchEngineSaveRequest req) {
        ModelService ms;
        if (req.getId() != null) {
            ms = modelServiceRepo.findById(req.getId())
                    .orElseThrow(() -> new ChannelNotFoundException(req.getId()));
        } else {
            // 创建：校验 service_code 唯一性
            if (modelServiceRepo.existsByServiceCode(req.getServiceCode())) {
                throw new ConfigException("DUPLICATE_SERVICE_CODE", "渠道编码已存在：" + req.getServiceCode());
            }
            ms = new ModelService();
            ms.setServiceCode(req.getServiceCode());
            ms.setServiceGroup(GatewayConstants.GROUP_SEARCH);
        }

        if (req.getServiceName() != null) ms.setServiceName(req.getServiceName());
        if (req.getProtocol() != null) {
            String protocol = req.getProtocol().trim().toUpperCase(Locale.ROOT);
            if (!Set.of(GatewayConstants.ENGINE_ANYSEARCH, GatewayConstants.ENGINE_DOUBAO,
                    GatewayConstants.ENGINE_TAVILY).contains(protocol)) {
                throw new ConfigException("UNSUPPORTED_SEARCH_PROTOCOL", "不支持的搜索协议：" + protocol);
            }
            ms.setProtocol(protocol);
        }
        if (req.getBaseUrl() != null) ms.setBaseUrl(req.getBaseUrl());
        if (req.getPriority() != null) ms.setPriority(req.getPriority().trim().toUpperCase(Locale.ROOT));
        if (req.getWeight() != null) ms.setWeight(req.getWeight());
        if (req.getTimeoutMs() != null) ms.setTimeoutMs(req.getTimeoutMs());
        if (req.getMaxRetries() != null) ms.setMaxRetries(req.getMaxRetries());
        if (req.getKeyStrategy() != null) ms.setKeyStrategy(req.getKeyStrategy().trim().toUpperCase(Locale.ROOT));
        if (req.getAutoBan() != null) ms.setAutoBan(req.getAutoBan());
        if (req.getStatus() != null) ms.setStatus(req.getStatus().trim().toUpperCase(Locale.ROOT));
        if (req.getAffinityTtl() != null) ms.setAffinityTtl(req.getAffinityTtl());

        // AK/SK：只在有提供非空值时覆盖写入 extra_config
        Map<String, Object> extra = ms.getExtraConfig() != null ? new HashMap<>(ms.getExtraConfig()) : new HashMap<>();
        if (req.getAk() != null && !req.getAk().isBlank()) {
            extra.put("ak", cryptoUtil.encrypt(req.getAk()));
        }
        if (req.getSk() != null && !req.getSk().isBlank()) {
            extra.put("sk", cryptoUtil.encrypt(req.getSk()));
        }
        if (req.getExtraConfig() != null) {
            extra.putAll(req.getExtraConfig());
        }
        if (!extra.isEmpty()) ms.setExtraConfig(extra);

        ModelService saved = modelServiceRepo.save(ms);
        keySelector.resetCursor(saved.getId());
        log.info("[SearchConfig] 保存搜索引擎渠道：id={}, code={}, status={}",
                saved.getId(), saved.getServiceCode(), saved.getStatus());
        return toDetailVO(saved);
    }

    @Override
    @Transactional
    public void toggleEngine(Long id, boolean enabled) {
        ModelService ms = modelServiceRepo.findById(id)
                .orElseThrow(() -> new ChannelNotFoundException(id));
        String old = ms.getStatus();
        String target = enabled ? ServiceStatusEnum.ENABLED.getCode() : ServiceStatusEnum.DISABLED_MANUAL.getCode();
        if (!Objects.equals(old, target)) {
            ms.setStatus(target);
            modelServiceRepo.save(ms);
            log.info("[SearchConfig] 切换渠道状态 id={}: {} → {}", id, old, target);
        }
    }

    @Override
    @Transactional
    public String deleteEngine(Long id) {
        ModelService ms = modelServiceRepo.findById(id)
                .orElseThrow(() -> new ChannelNotFoundException(id));
        String code = ms.getServiceCode();
        modelKeyRepo.deleteAllByServiceId(id);
        modelServiceRepo.delete(ms);
        keySelector.resetCursor(id);
        log.info("[SearchConfig] 删除搜索引擎渠道 id={}, code={}", id, code);
        return code;
    }

    // ============================================================
    // 管理端 - API Key CRUD
    // ============================================================

    @Override
    public List<ModelKeyDetailVO> listKeys(Long serviceId) {
        List<ModelKey> keys = modelKeyRepo.findByServiceId(serviceId);
        return keys.stream().map(this::toKeyDetailVO).toList();
    }

    @Override
    @Transactional
    public ModelKeyDetailVO saveKey(ModelKeySaveRequest req) {
        if (!modelServiceRepo.existsById(req.getServiceId())) {
            throw new ChannelNotFoundException(req.getServiceId());
        }
        ModelKey mk;
        if (req.getId() != null) {
            mk = modelKeyRepo.findById(req.getId())
                    .orElseThrow(() -> new ConfigException("KEY_NOT_FOUND", "API Key 不存在，ID=" + req.getId()));
            // 更新：apiKeyPlain 有值则重新加密；空值表示不修改
            if (req.getApiKeyPlain() != null && !req.getApiKeyPlain().isBlank()) {
                mk.setApiKeyCipher(cryptoUtil.encrypt(req.getApiKeyPlain()));
            }
        } else {
            if (req.getApiKeyPlain() == null || req.getApiKeyPlain().isBlank()) {
                throw new ConfigException("EMPTY_API_KEY", "新增 Key 必须提供 apiKeyPlain");
            }
            mk = new ModelKey();
            mk.setServiceId(req.getServiceId());
            mk.setApiKeyCipher(cryptoUtil.encrypt(req.getApiKeyPlain()));
        }
        if (req.getKeyLabel() != null) mk.setKeyLabel(req.getKeyLabel());
        if (req.getKeyStatus() != null) mk.setKeyStatus(req.getKeyStatus().trim().toUpperCase(Locale.ROOT));
        if (req.getQuotaLimit() != null) mk.setQuotaLimit(req.getQuotaLimit());

        ModelKey saved = modelKeyRepo.save(mk);
        keySelector.resetCursor(req.getServiceId());
        log.info("[SearchConfig] 保存 API Key：id={}, serviceId={}, status={}",
                saved.getId(), saved.getServiceId(), saved.getKeyStatus());
        return toKeyDetailVO(saved);
    }

    @Override
    @Transactional
    public void toggleKey(Long keyId, boolean enabled) {
        ModelKey mk = modelKeyRepo.findById(keyId)
                .orElseThrow(() -> new ConfigException("KEY_NOT_FOUND", "API Key 不存在，ID=" + keyId));
        String old = mk.getKeyStatus();
        String target = enabled ? ServiceStatusEnum.ENABLED.getCode() : ServiceStatusEnum.DISABLED_MANUAL.getCode();
        if (!Objects.equals(old, target)) {
            mk.setKeyStatus(target);
            modelKeyRepo.save(mk);
            keySelector.resetCursor(mk.getServiceId());
            log.info("[SearchConfig] 切换 Key 状态 id={}: {} → {}", keyId, old, target);
        }
    }

    @Override
    @Transactional
    public void deleteKey(Long keyId) {
        ModelKey mk = modelKeyRepo.findById(keyId)
                .orElseThrow(() -> new ConfigException("KEY_NOT_FOUND", "API Key 不存在，ID=" + keyId));
        Long sid = mk.getServiceId();
        modelKeyRepo.delete(mk);
        keySelector.resetCursor(sid);
        log.info("[SearchConfig] 删除 API Key id={}, serviceId={}", keyId, sid);
    }

    // ============================================================
    // 管理端 - 搜索全局配置
    // ============================================================

    @Override
    public SearchGlobalSettings getGlobalSettingsForEdit() {
        return getGlobalSettings();
    }

    @Override
    @Transactional
    public SearchGlobalSettings saveGlobalSettings(SearchGlobalConfigSaveRequest req) {
        SearchGlobalConfig cfg = globalConfigRepo.getSingleton();
        if (cfg.getId() == null) {
            cfg.setId(SearchGlobalConfig.SINGLETON_ID);
        }
        if (req.getRoutingStrategy() != null && !req.getRoutingStrategy().isBlank()) {
            cfg.setRoutingStrategy(req.getRoutingStrategy().trim().toUpperCase(Locale.ROOT));
        }
        if (req.getPrimaryEngine() != null && !req.getPrimaryEngine().isBlank()) {
            cfg.setPrimaryEngine(req.getPrimaryEngine().trim().toUpperCase(Locale.ROOT));
        }
        if (req.getCrossValidateEnabled() != null) {
            cfg.setCrossValidateEnabled(req.getCrossValidateEnabled());
        }
        if (req.getCrossValidateMinAgree() != null) {
            if (req.getCrossValidateMinAgree() < 1) {
                throw new ConfigException("INVALID_MIN_AGREE", "交叉验证最少同意数必须≥1（防幻觉推荐≥2）");
            }
            cfg.setCrossValidateMinAgree(req.getCrossValidateMinAgree());
        }
        if (req.getCrossValidateCosineThr() != null) {
            double thr = req.getCrossValidateCosineThr();
            if (thr < 0.0 || thr > 1.0) {
                throw new ConfigException("INVALID_COSINE_THR", "余弦阈值必须在 0.0~1.0 之间");
            }
            cfg.setCrossValidateCosineThr(thr);
        }
        SearchGlobalConfig saved = globalConfigRepo.save(cfg);
        log.info("[SearchConfig] 保存全局配置：strategy={}, primary={}, cross={}, agree={}, cosine={}",
                saved.getRoutingStrategy(), saved.getPrimaryEngine(),
                saved.getCrossValidateEnabled(), saved.getCrossValidateMinAgree(), saved.getCrossValidateCosineThr());

        SearchGlobalSettings s = new SearchGlobalSettings();
        s.setRoutingStrategy(saved.getRoutingStrategy());
        s.setPrimaryEngine(normalizePrimaryEngine(saved.getPrimaryEngine()));
        s.setCrossValidateEnabled(saved.getCrossValidateEnabled());
        s.setCrossValidateMinAgreeCount(saved.getCrossValidateMinAgree());
        s.setCrossValidateCosineThreshold(saved.getCrossValidateCosineThr());
        return s;
    }

    // ============================================================
    // internal - mapping
    // ============================================================

    private SearchEngineConfig toEngineConfig(ModelService ms) {
        SearchEngineConfig cfg = new SearchEngineConfig();
        cfg.setEngineCode(ms.getProtocol());
        cfg.setDisplayName(ms.getServiceName());
        cfg.setEnabled(ServiceStatusEnum.ENABLED.getCode().equalsIgnoreCase(ms.getStatus()));
        cfg.setBaseUrl(ms.getBaseUrl());
        cfg.setPriority(ms.getPriority());
        cfg.setWeight(ms.getWeight());
        cfg.setTimeoutMs(ms.getTimeoutMs());
        cfg.setMaxRetries(ms.getMaxRetries());

        // 按 Key 策略选 1 个启用 Key
        List<ModelKey> enabledKeys = modelKeyRepo.findByServiceIdAndKeyStatus(
                ms.getId(), ServiceStatusEnum.ENABLED.getCode());
        if (!enabledKeys.isEmpty()) {
            KeyStrategyEnum strategy = KeyStrategyEnum.fromCode(ms.getKeyStrategy());
            ModelKey picked = keySelector.select(enabledKeys, strategy, ms.getId());
            if (picked != null) {
                cfg.setApiKey(decryptKey(picked.getApiKeyCipher()));
            }
        }

        // 扩展配置：Doubao 取 ak/sk（密文解密后赋值到 ak/sk 明文字段）
        Map<String, Object> extra = ms.getExtraConfig() != null
                ? new HashMap<>(ms.getExtraConfig()) : new HashMap<>();
        Object akEnc = extra.get("ak");
        Object skEnc = extra.get("sk");
        if (akEnc != null) cfg.setAk(decryptKey(String.valueOf(akEnc)));
        if (skEnc != null) cfg.setSk(decryptKey(String.valueOf(skEnc)));
        cfg.setExtra(extra);

        return cfg;
    }

    private SearchEngineDetailVO toDetailVO(ModelService ms) {
        SearchEngineDetailVO vo = new SearchEngineDetailVO();
        vo.setId(ms.getId());
        vo.setServiceCode(ms.getServiceCode());
        vo.setServiceName(ms.getServiceName());
        vo.setProtocol(ms.getProtocol());
        vo.setBaseUrl(ms.getBaseUrl());
        vo.setServiceGroup(ms.getServiceGroup());
        vo.setPriority(ms.getPriority());
        vo.setWeight(ms.getWeight());
        vo.setTimeoutMs(ms.getTimeoutMs());
        vo.setMaxRetries(ms.getMaxRetries());
        vo.setKeyStrategy(ms.getKeyStrategy());
        vo.setAutoBan(ms.getAutoBan());
        vo.setStatus(ms.getStatus());
        vo.setAffinityTtl(ms.getAffinityTtl());
        vo.setCreatedAt(ms.getCreatedAt());
        vo.setUpdatedAt(ms.getUpdatedAt());
        vo.setKeyCount((int) modelKeyRepo.countByServiceId(ms.getId()));
        vo.setEnabledKeyCount((int) modelKeyRepo.countByServiceIdAndKeyStatus(
                ms.getId(), ServiceStatusEnum.ENABLED.getCode()));

        // 最近健康检测结果
        healthRepo.findTopByServiceIdOrderByCheckedAtDesc(ms.getId()).ifPresent(h -> {
            vo.setLastHealthResult(h.getCheckResult());
            vo.setLastHealthAt(h.getCheckedAt());
        });
        // 连续失败：查 t_model_key 最大 fail_count 近似
        List<ModelKey> keys = modelKeyRepo.findByServiceId(ms.getId());
        int max = keys.stream().mapToInt(k -> k.getFailCount() == null ? 0 : k.getFailCount()).max().orElse(0);
        vo.setFailCount(max);

        // AK/SK 脱敏（不解密，直接对密文 mask）
        Map<String, Object> extra = ms.getExtraConfig();
        vo.setExtraConfig(extra);
        if (extra != null) {
            if (extra.get("ak") != null) vo.setAkRaw(String.valueOf(extra.get("ak")));
            if (extra.get("sk") != null) vo.setSkRaw(String.valueOf(extra.get("sk")));
        }
        return vo;
    }

    private ModelKeyDetailVO toKeyDetailVO(ModelKey mk) {
        ModelKeyDetailVO vo = new ModelKeyDetailVO();
        vo.setId(mk.getId());
        vo.setServiceId(mk.getServiceId());
        vo.setKeyLabel(mk.getKeyLabel());
        vo.setApiKeyCipherRaw(mk.getApiKeyCipher());
        vo.setKeyStatus(mk.getKeyStatus());
        vo.setQuotaUsed(mk.getQuotaUsed());
        vo.setQuotaLimit(mk.getQuotaLimit());
        vo.setLastUsedAt(mk.getLastUsedAt());
        vo.setLastFailAt(mk.getLastFailAt());
        vo.setFailCount(mk.getFailCount());
        vo.setCreatedAt(mk.getCreatedAt());
        vo.setUpdatedAt(mk.getUpdatedAt());
        return vo;
    }

    /**
     * 将 DB 中 primary_engine 值归一为标准引擎编码 ANYSEARCH / DOUBAO / TAVILY
     */
    private String normalizePrimaryEngine(String raw) {
        if (raw == null) return GatewayConstants.ENGINE_ANYSEARCH;
        String up = raw.toUpperCase(Locale.ROOT);
        if (up.contains("ANY")) return GatewayConstants.ENGINE_ANYSEARCH;
        if (up.contains("DOUBAO") || up.contains("VOLC") || up.contains("AQUA")) return GatewayConstants.ENGINE_DOUBAO;
        if (up.contains("TAVILY")) return GatewayConstants.ENGINE_TAVILY;
        return raw;
    }

    /**
     * API Key 解密
     */
    private String decryptKey(String cipher) {
        return cryptoUtil.decrypt(cipher);
    }
}
