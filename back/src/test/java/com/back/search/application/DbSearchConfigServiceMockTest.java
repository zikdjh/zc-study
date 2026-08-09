package com.back.search.application;

import com.back.shared.enums.SearchRoutingStrategyEnum;
import com.back.shared.exception.ChannelNotFoundException;
import com.back.shared.exception.ConfigException;
import com.back.shared.util.ChannelSelector;
import com.back.shared.util.CryptoUtil;
import com.back.shared.util.KeySelector;
import com.back.interfaces.admin.search.dto.SearchEngineSaveRequest;
import com.back.interfaces.admin.search.dto.SearchGlobalConfigSaveRequest;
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
 *   <li>saveEngine：新增(编码不存在) / 编码重复抛异常 / 编辑时 id 不存在抛异常</li>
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
    @DisplayName("saveEngine 搜索引擎 CRUD")
    class SaveEngineTests {

        @Test
        @DisplayName("新增引擎：编码不存在时应该保存并返回 VO")
        void should_save_new_engine_when_code_not_duplicate() {
            // Given
            SearchEngineSaveRequest req = new SearchEngineSaveRequest();
            req.setServiceCode("ANYSEARCH");
            req.setServiceName("AnySearch");
            req.setProtocol("anysearch");
            req.setBaseUrl("https://api.anysearch.test/v1");
            req.setPriority("PRIMARY");
            req.setWeight(100);
            req.setTimeoutMs(15000);
            req.setMaxRetries(2);
            req.setKeyStrategy("ROUND_ROBIN");
            req.setAutoBan(true);
            req.setStatus("ENABLED");
            req.setAk("test-ak-plain");
            req.setSk("test-sk-plain");

            when(modelServiceRepo.existsByServiceCode("ANYSEARCH")).thenReturn(false);
            when(cryptoUtil.encrypt("test-ak-plain")).thenReturn("ENC[ak]");
            when(cryptoUtil.encrypt("test-sk-plain")).thenReturn("ENC[sk]");
            when(modelServiceRepo.save(any(ModelService.class))).thenAnswer(inv -> {
                ModelService ms = inv.getArgument(0);
                ms.setId(11L);
                return ms;
            });

            // When
            var vo = searchConfigService.saveEngine(req);

            // Then
            assertNotNull(vo);
            assertEquals(11L, vo.getId());
            assertEquals("ANYSEARCH", vo.getServiceCode());
            assertEquals("AnySearch", vo.getServiceName());
            assertEquals("ANYSEARCH", vo.getProtocol());
            assertEquals("ENABLED", vo.getStatus());
            verify(modelServiceRepo, times(1)).save(argThat(ms ->
                    "ANYSEARCH".equals(ms.getServiceCode())
                            && "SEARCH".equals(ms.getServiceGroup())
                            && ms.getExtraConfig() != null
                            && "ENC[ak]".equals(ms.getExtraConfig().get("ak"))
                            && "ENC[sk]".equals(ms.getExtraConfig().get("sk"))
            ));
            verify(keySelector, times(1)).resetCursor(11L);
        }

        @Test
        @DisplayName("新增引擎：编码已存在时抛 ConfigException DUPLICATE_SERVICE_CODE")
        void should_throw_when_service_code_duplicate() {
            SearchEngineSaveRequest req = new SearchEngineSaveRequest();
            req.setServiceCode("DOUBAO");
            req.setServiceName("Doubao");
            req.setProtocol("doubao");
            when(modelServiceRepo.existsByServiceCode("DOUBAO")).thenReturn(true);

            ConfigException ex = assertThrows(ConfigException.class,
                    () -> searchConfigService.saveEngine(req));
            assertEquals("DUPLICATE_SERVICE_CODE", ex.getCode());
            verify(modelServiceRepo, never()).save(any());
        }

        @Test
        @DisplayName("编辑引擎：id 不存在时抛 ChannelNotFoundException")
        void should_throw_when_edit_id_not_found() {
            SearchEngineSaveRequest req = new SearchEngineSaveRequest();
            req.setId(999L);
            req.setServiceName("Not Found");
            when(modelServiceRepo.findById(999L)).thenReturn(Optional.empty());

            assertThrows(ChannelNotFoundException.class,
                    () -> searchConfigService.saveEngine(req));
            verify(modelServiceRepo, never()).save(any());
        }

        @Test
        @DisplayName("编辑引擎：id 存在时只覆盖提供的字段，空 AK/SK 不覆盖")
        void should_partial_update_when_edit() {
            // Given
            ModelService existing = new ModelService();
            existing.setId(2L);
            existing.setServiceCode("TAVILY");
            existing.setServiceGroup("SEARCH");
            existing.setServiceName("Tavily Old");
            existing.setStatus("ENABLED");
            HashMap<String, Object> extra = new HashMap<>();
            extra.put("ak", "ENC[old-ak]");
            extra.put("sk", "ENC[old-sk]");
            existing.setExtraConfig(extra);
            when(modelServiceRepo.findById(2L)).thenReturn(Optional.of(existing));
            when(modelServiceRepo.save(any(ModelService.class))).thenAnswer(inv -> inv.getArgument(0));

            SearchEngineSaveRequest req = new SearchEngineSaveRequest();
            req.setId(2L);
            req.setServiceName("Tavily New"); // 仅修改名称
            req.setAk(null); // null 不覆盖
            req.setSk("");   // 空串也不覆盖

            // When
            var vo = searchConfigService.saveEngine(req);

            // Then
            assertEquals("Tavily New", vo.getServiceName());
            verify(modelServiceRepo).save(argThat(ms ->
                    "ENC[old-ak]".equals(ms.getExtraConfig().get("ak"))
                            && "ENC[old-sk]".equals(ms.getExtraConfig().get("sk"))
            ));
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
        when(modelKeyRepo.findByServiceId(7L)).thenReturn(Collections.emptyList());
        assertTrue(searchConfigService.listKeys(7L).isEmpty());
    }
}
