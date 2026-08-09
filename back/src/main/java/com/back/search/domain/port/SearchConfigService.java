package com.back.search.domain.port;

import com.back.shared.web.PageResult;
import com.back.interfaces.admin.search.dto.*;
import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchGlobalSettings;

import java.util.List;
import java.util.Optional;

/**
 * 搜索配置 SPI 接口
 *
 * <p>从数据字典 t_model_service + t_search_global_config 读取搜索配置
 *
 * <p>业务层统一通过本接口获取搜索配置，不直接依赖 DB
 *
 * <p>管理端写操作（新增/更新/删除渠道和 Key）亦通过本接口统一入口
 */
public interface SearchConfigService {

    // ============================================================
    // 读接口（业务层/网关使用）
    // ============================================================

    /** 获取搜索全局配置（路由策略、主引擎、交叉验证参数） */
    SearchGlobalSettings getGlobalSettings();

    /** 获取所有启用的搜索引擎列表，按优先级 P0→P1→P2 + 同层权重降序排列 */
    List<SearchEngineConfig> getEnabledEngines();

    /**
     * 按引擎编码（ANYSEARCH/DOUBAO/TAVILY）获取配置
     * @param engineCode 引擎编码（大小写不敏感）
     */
    Optional<SearchEngineConfig> getEngineByCode(String engineCode);

    /** 获取主引擎配置（根据全局 primaryEngine） */
    default Optional<SearchEngineConfig> getPrimaryEngine() {
        SearchGlobalSettings gs = getGlobalSettings();
        return gs == null || gs.getPrimaryEngine() == null
                ? Optional.empty()
                : getEngineByCode(gs.getPrimaryEngine());
    }

    /**
     * 获取交叉验证所需的引擎列表（路由策略允许的引擎集合）
     * AGENT_DIRECTED：默认仅主引擎 + 需显式追加其他引擎；此处返回所有启用引擎让上层按策略过滤
     */
    default List<SearchEngineConfig> getCrossValidateCandidates() {
        return getEnabledEngines();
    }

    /**
     * 选择一个可用引擎（优先级分层 + 同层加权随机）
     *
     * @param preferred 可选首选引擎编码，命中则直接返回（不参与加权）
     * @return 选中的引擎配置；无启用引擎返回 Optional.empty()
     */
    Optional<SearchEngineConfig> selectEngine(String preferred);

    // ============================================================
    // 管理端 - 搜索引擎渠道 CRUD
    // ============================================================

    /** 分页查询搜索引擎渠道列表 */
    PageResult<SearchEngineDetailVO> pageEngines(int pageNum, int pageSize, String keyword, String status);

    /** 获取单个渠道详情（含脱敏 Key） */
    Optional<SearchEngineDetailVO> getEngineDetail(Long id);

    /** 创建/更新 搜索引擎渠道（AK/SK 有值则重新加密写入 extra_config） */
    SearchEngineDetailVO saveEngine(SearchEngineSaveRequest req);

    /** 启用/禁用渠道（手动：ENABLED ↔ DISABLED_MANUAL） */
    void toggleEngine(Long id, boolean enabled);

    /** 删除渠道（连同 Key 一起删除，返回被删渠道编码） */
    String deleteEngine(Long id);

    // ============================================================
    // 管理端 - API Key CRUD
    // ============================================================

    /** 列出某渠道的所有 Key（脱敏显示） */
    List<ModelKeyDetailVO> listKeys(Long serviceId);

    /** 新增/更新 Key（明文传入，后端加密保存） */
    ModelKeyDetailVO saveKey(ModelKeySaveRequest req);

    /** 启用/禁用 Key（手动） */
    void toggleKey(Long keyId, boolean enabled);

    /** 删除单个 Key */
    void deleteKey(Long keyId);

    // ============================================================
    // 管理端 - 搜索全局配置
    // ============================================================

    /** 获取全局配置（同 getGlobalSettings，但返回管理端视图，可编辑） */
    SearchGlobalSettings getGlobalSettingsForEdit();

    /** 保存全局配置（校验后写单例表） */
    SearchGlobalSettings saveGlobalSettings(SearchGlobalConfigSaveRequest req);
}
