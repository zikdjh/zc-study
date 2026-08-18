package com.back.search.application;

import com.back.shared.enums.SearchRoutingStrategyEnum;
import com.back.shared.exception.ChannelNotFoundException;
import com.back.shared.exception.ConfigException;
import com.back.shared.util.ChannelSelector;
import com.back.shared.util.CryptoUtil;
import com.back.shared.util.KeySelector;
import com.back.interfaces.admin.search.dto.SearchEngineSaveRequest;
import com.back.interfaces.admin.search.dto.SearchGlobalConfigSaveRequest;
import com.back.interfaces.admin.search.dto.ModelKeySaveRequest;
import com.back.search.domain.model.ModelKey;
import com.back.search.domain.model.ModelService;
import com.back.search.domain.model.SearchGlobalConfig;
import com.back.search.infrastructure.persistence.DbSearchConfigServiceImpl;
import com.back.search.infrastructure.persistence.repository.ChannelHealthRepository;
import com.back.search.infrastructure.persistence.repository.ModelKeyRepository;
import com.back.search.infrastructure.persistence.repository.ModelServiceRepository;
import com.back.search.infrastructure.persistence.repository.SearchGlobalConfigRepository;
import com.back.search.domain.model.SearchGlobalSettings;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.Collections;
import java.util.HashMap;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * 搜索配置服务单元测试（纯 Mock 层，不依赖 DB / Spring 容器）
 *
 * <p>覆盖：
 * <ul>
 *   <li>saveEngine：固定目录不可新增 / 编辑时强制使用目录字段 / id 不存在抛异常</li>
 *   <li>saveKey：云供应商 Key 加密保存 / SearXNG 禁止配置 Key</li>
 *   <li>saveGlobalSettings：同意数<1 抛异常 / 余弦越界抛异常 / 正常保存返回正确值</li>
 * </ul>
 */
@ExtendWith(MockitoExtension.class)
class DbSearchConfigServiceMockTest {

    @Mock ModelServiceRepository modelServiceRepo;
    @Mock ModelKeyRepository modelKeyRepo;
    @Mock SearchGlobalConfigRepository globalConfigRepo;
    @Mock ChannelHealthRepository healthRepo;
    @Mock CryptoUtil cryptoUtil;
    @Mock KeySelector keySelector;
    @Mock ChannelSelector channelSelector;

    @InjectMocks
    DbSearchConfigServiceImpl searchConfigService;

    // ============================================================
    // saveEngine 相关
    // ============================================================

    @Nested
    @DisplayName("saveEngine 固定搜索供应商配置")
    class SaveEngineTests {

        @Test
        @DisplayName("固定目录不允许新增任意供应商")
        void should_reject_new_provider() {
            SearchEngineSaveRequest req = new SearchEngineSaveRequest();

            ConfigException ex = assertThrows(ConfigException.class,
                    () -> searchConfigService.saveEngine(req));
            assertEquals("FIXED_PROVIDER_CATALOG", ex.getCode());
            verify(modelServiceRepo, never()).save(any());
        }

        @Test
        @DisplayName("编辑引擎：id 不存在时抛 ChannelNotFoundException")
        void should_throw_when_edit_id_not_found() {
            SearchEngineSaveRequest req = new SearchEngineSaveRequest();
            req.setId(999L);
            when(modelServiceRepo.findById(999L)).thenReturn(Optional.empty());

            assertThrows(ChannelNotFoundException.class,
                    () -> searchConfigService.saveEngine(req));
            verify(modelServiceRepo, never()).save(any());
        }

        @Test
        @DisplayName("编辑引擎：目录字段固定，只更新运行参数")
        void should_update_operational_fields_and_restore_catalog_values() {
            ModelService existing = new ModelService();
            existing.setId(2L);
            existing.setServiceCode("TAVILY");
            existing.setServiceGroup("SEARCH");
            existing.setProtocol("TAVILY");
            existing.setServiceName("stale-name");
            existing.setBaseUrl("https://stale.example");
            existing.setPriority("P9");
            existing.setWeight(1);
            existing.setStatus("ENABLED");
            when(modelServiceRepo.findById(2L)).thenReturn(Optional.of(existing));
            when(modelServiceRepo.save(any(ModelService.class))).thenAnswer(inv -> inv.getArgument(0));
            when(modelKeyRepo.findByServiceId(2L)).thenReturn(Collections.emptyList());

            SearchEngineSaveRequest req = new SearchEngineSaveRequest();
            req.setId(2L);
            req.setTimeoutMs(12000);
            req.setMaxRetries(4);
            req.setKeyStrategy("random");
            req.setAutoBan(false);
            req.setStatus("disabled_manual");
            req.setAffinityTtl(900);

            var vo = searchConfigService.saveEngine(req);

            assertEquals("Tavily", vo.getServiceName());
            assertEquals("TAVILY", vo.getProtocol());
            assertEquals("P1", vo.getPriority());
            assertEquals(90, vo.getWeight());
            verify(modelServiceRepo).save(argThat(ms ->
                    "https://api.tavily.com".equals(ms.getBaseUrl())
                            && ms.getTimeoutMs() == 12000
                            && ms.getMaxRetries() == 4
                            && "RANDOM".equals(ms.getKeyStrategy())
                            && !ms.getAutoBan()
                            && "DISABLED_MANUAL".equals(ms.getStatus())
                            && ms.getAffinityTtl() == 900
            ));
            verify(keySelector).resetCursor(2L);
        }
    }

    @Nested
    @DisplayName("saveKey 多 API Key 配置")
    class SaveKeyTests {

        @Test
        @DisplayName("云供应商新增 Key 时加密并保存")
        void should_encrypt_and_save_cloud_provider_key() {
            ModelService service = managedService(3L, "EXA");
            when(modelServiceRepo.findById(3L)).thenReturn(Optional.of(service));
            when(cryptoUtil.encrypt("plain-test-key")).thenReturn("ENC[test]");
            when(modelKeyRepo.save(any(ModelKey.class))).thenAnswer(inv -> {
                ModelKey key = inv.getArgument(0);
                key.setId(31L);
                return key;
            });

            ModelKeySaveRequest req = new ModelKeySaveRequest();
            req.setServiceId(3L);
            req.setKeyLabel("secondary");
            req.setApiKeyPlain("plain-test-key");

            var vo = searchConfigService.saveKey(req);

            assertEquals(31L, vo.getId());
            assertEquals("secondary", vo.getKeyLabel());
            verify(modelKeyRepo).save(argThat(key ->
                    key.getServiceId() == 3L
                            && "ENC[test]".equals(key.getApiKeyCipher())
                            && "ENABLED".equals(key.getKeyStatus())
            ));
            verify(keySelector).resetCursor(3L);
        }

        @Test
        @DisplayName("本地 SearXNG 禁止配置 API Key")
        void should_reject_key_for_searxng() {
            when(modelServiceRepo.findById(7L)).thenReturn(Optional.of(managedService(7L, "SEARXNG")));
            ModelKeySaveRequest req = new ModelKeySaveRequest();
            req.setServiceId(7L);
            req.setApiKeyPlain("unused");

            ConfigException ex = assertThrows(ConfigException.class,
                    () -> searchConfigService.saveKey(req));

            assertEquals("KEYLESS_PROVIDER", ex.getCode());
            verify(modelKeyRepo, never()).save(any());
            verify(cryptoUtil, never()).encrypt(anyString());
        }
    }

    // ============================================================
    // saveGlobalSettings 相关
    // ============================================================

    @Nested
    @DisplayName("saveGlobalSettings 全局配置")
    class GlobalSettingsTests {

        @Test
        @DisplayName("交叉验证最少同意数 <1 抛 ConfigException")
        void should_reject_min_agree_less_than_1() {
            SearchGlobalConfigSaveRequest req = new SearchGlobalConfigSaveRequest();
            req.setCrossValidateMinAgree(0);
            mockSingletonCfg();

            ConfigException ex = assertThrows(ConfigException.class,
                    () -> searchConfigService.saveGlobalSettings(req));
            assertEquals("INVALID_MIN_AGREE", ex.getCode());
        }

        @Test
        @DisplayName("余弦阈值 <0 抛 ConfigException")
        void should_reject_cosine_less_than_0() {
            SearchGlobalConfigSaveRequest req = new SearchGlobalConfigSaveRequest();
            req.setCrossValidateCosineThr(-0.1);
            mockSingletonCfg();

            ConfigException ex = assertThrows(ConfigException.class,
                    () -> searchConfigService.saveGlobalSettings(req));
            assertEquals("INVALID_COSINE_THR", ex.getCode());
        }

        @Test
        @DisplayName("余弦阈值 >1 抛 ConfigException")
        void should_reject_cosine_greater_than_1() {
            SearchGlobalConfigSaveRequest req = new SearchGlobalConfigSaveRequest();
            req.setCrossValidateCosineThr(1.5);
            mockSingletonCfg();

            ConfigException ex = assertThrows(ConfigException.class,
                    () -> searchConfigService.saveGlobalSettings(req));
            assertEquals("INVALID_COSINE_THR", ex.getCode());
        }

        @Test
        @DisplayName("正常保存：值正确回写，含路由策略大写化")
        void should_save_settings_and_return_settings() {
            // Given
            SearchGlobalConfig cfg = new SearchGlobalConfig();
            cfg.setId(SearchGlobalConfig.SINGLETON_ID);
            when(globalConfigRepo.getSingleton()).thenReturn(cfg);
            when(globalConfigRepo.save(any(SearchGlobalConfig.class))).thenAnswer(inv -> inv.getArgument(0));

            SearchGlobalConfigSaveRequest req = new SearchGlobalConfigSaveRequest();
            req.setRoutingStrategy("agent_directed");
            req.setPrimaryEngine("doubao");
            req.setCrossValidateEnabled(true);
            req.setCrossValidateMinAgree(2);
            req.setCrossValidateCosineThr(0.92);

            // When
            SearchGlobalSettings s = searchConfigService.saveGlobalSettings(req);

            // Then
            assertEquals(SearchRoutingStrategyEnum.AGENT_DIRECTED.getCode(), s.getRoutingStrategy());
            assertTrue(s.isCrossValidateEnabled());
            assertEquals(2, s.getCrossValidateMinAgreeCount());
            assertEquals(0.92, s.getCrossValidateCosineThreshold());
            verify(globalConfigRepo).save(argThat(c ->
                    "AGENT_DIRECTED".equals(c.getRoutingStrategy())
                            && "DOUBAO".equals(c.getPrimaryEngine())
                            && Boolean.TRUE.equals(c.getCrossValidateEnabled())
                            && c.getCrossValidateMinAgree() == 2
                            && c.getCrossValidateCosineThr() == 0.92
            ));
        }

        private void mockSingletonCfg() {
            SearchGlobalConfig cfg = new SearchGlobalConfig();
            cfg.setId(SearchGlobalConfig.SINGLETON_ID);
            when(globalConfigRepo.getSingleton()).thenReturn(cfg);
            when(globalConfigRepo.save(any())).thenAnswer(inv -> inv.getArgument(0));
        }
    }

    // ============================================================
    // getEnabledEngines / listKeys 等边界
    // ============================================================

    @Test
    @DisplayName("getEnabledEngines：无启用渠道返回空列表")
    void should_return_empty_when_no_enabled_engines() {
        when(modelServiceRepo.findEnabledSearchEngines()).thenReturn(Collections.emptyList());
        assertTrue(searchConfigService.getEnabledEngines().isEmpty());
    }

    @Test
    @DisplayName("listKeys：serviceId 下无 Key 返回空列表")
    void should_return_empty_keys_when_none() {
        when(modelServiceRepo.findById(6L)).thenReturn(Optional.of(managedService(6L, "DOUBAO")));
        when(modelKeyRepo.findByServiceId(6L)).thenReturn(Collections.emptyList());
        assertTrue(searchConfigService.listKeys(6L).isEmpty());
    }

    private ModelService managedService(Long id, String protocol) {
        ModelService service = new ModelService();
        service.setId(id);
        service.setServiceCode(protocol + "_DEFAULT");
        service.setServiceName(protocol);
        service.setProtocol(protocol);
        service.setBaseUrl("https://example.invalid");
        service.setServiceGroup("SEARCH");
        service.setStatus("ENABLED");
        return service;
    }
}
