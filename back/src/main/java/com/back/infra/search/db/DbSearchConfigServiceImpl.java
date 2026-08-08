package com.back.infra.search.db;

import com.back.entity.gateway.ModelKey;
import com.back.entity.gateway.ModelService;
import com.back.entity.gateway.SearchGlobalConfig;
import com.back.repository.gateway.ModelKeyRepository;
import com.back.repository.gateway.ModelServiceRepository;
import com.back.repository.gateway.SearchGlobalConfigRepository;
import com.back.spi.search.SearchConfigService;
import com.back.spi.search.dto.SearchEngineConfig;
import com.back.spi.search.dto.SearchGlobalSettings;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.*;
import java.util.stream.Collectors;

/**
 * 搜索配置实现（读数据字典 DB）
 *
 * <p>数据来源：
 * <ul>
 *   <li>搜索引擎列表：t_model_service WHERE service_group='SEARCH' + 关联 t_model_key</li>
 *   <li>全局配置：t_search_global_config 单例表</li>
 * </ul>
 *
 * <p>注意：API Key 解密逻辑此处简化为读取明文（生产环境应通过 AES-256-GCM 解码 ENC: 前缀）
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class DbSearchConfigServiceImpl implements SearchConfigService {

    private final ModelServiceRepository modelServiceRepo;
    private final ModelKeyRepository modelKeyRepo;
    private final SearchGlobalConfigRepository globalConfigRepo;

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

    // ------------------------------------------------------------
    // internal
    // ------------------------------------------------------------

    private SearchEngineConfig toEngineConfig(ModelService ms) {
        SearchEngineConfig cfg = new SearchEngineConfig();
        cfg.setEngineCode(ms.getProtocol());
        cfg.setDisplayName(ms.getServiceName());
        cfg.setEnabled("ENABLED".equalsIgnoreCase(ms.getStatus()));
        cfg.setBaseUrl(ms.getBaseUrl());
        cfg.setPriority(ms.getPriority());
        cfg.setWeight(ms.getWeight());
        cfg.setTimeoutMs(ms.getTimeoutMs());

        // 取第 1 个启用的 Key（简化：后续多 Key 策略由 KeySelector 处理）
        List<ModelKey> keys = modelKeyRepo.findByServiceIdAndKeyStatus(ms.getId(), "ENABLED");
        if (!keys.isEmpty()) {
            cfg.setApiKey(decryptKey(keys.get(0).getApiKeyCipher()));
        }

        // 扩展配置：Doubao 取 ak/sk
        Map<String, Object> extra = ms.getExtraConfig() != null
                ? new HashMap<>(ms.getExtraConfig()) : new HashMap<>();
        if (extra.containsKey("ak")) cfg.setAk(String.valueOf(extra.get("ak")));
        if (extra.containsKey("sk")) cfg.setSk(String.valueOf(extra.get("sk")));
        cfg.setExtra(extra);

        return cfg;
    }

    /**
     * 将 DB 中 primary_engine 值（可能是 anysearch-default / ANYSEARCH / bocha-default ...）
     * 归一为标准引擎编码：ANYSEARCH / BOCHA / DOUBAO / TAVILY
     */
    private String normalizePrimaryEngine(String raw) {
        if (raw == null) return "ANYSEARCH";
        String up = raw.toUpperCase(Locale.ROOT);
        if (up.contains("ANY")) return "ANYSEARCH";
        if (up.contains("BOCHA")) return "BOCHA";
        if (up.contains("DOUBAO") || up.contains("VOLC") || up.contains("AQUA")) return "DOUBAO";
        if (up.contains("TAVILY")) return "TAVILY";
        return raw;
    }

    /**
     * API Key 解密（占位实现，生产需对接 AES-256-GCM）
     * 约定：明文 "ENC:" 前缀则解密；否则视为开发期明文直返
     */
    private String decryptKey(String cipher) {
        if (cipher == null) return null;
        if (cipher.startsWith("ENC:")) {
            // TODO: 生产环境 AES-256-GCM 解密（密钥通过环境变量注入）
            log.warn("[DbSearchConfig] api_key 解密逻辑待接入 AES-256-GCM，当前只读原文");
            return cipher.substring(4);
        }
        return cipher;
    }
}
