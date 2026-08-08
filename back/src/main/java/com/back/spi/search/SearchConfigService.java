package com.back.spi.search;

import com.back.spi.search.dto.SearchEngineConfig;
import com.back.spi.search.dto.SearchGlobalSettings;

import java.util.List;
import java.util.Optional;

/**
 * 搜索配置 SPI 接口
 *
 * <p>从数据字典 t_model_service + t_search_global_config 读取搜索配置
 *
 * <p>业务层统一通过本接口获取搜索配置，不直接依赖 DB
 */
public interface SearchConfigService {

    /**
     * 获取搜索全局配置（路由策略、主引擎、交叉验证参数）
     */
    SearchGlobalSettings getGlobalSettings();

    /**
     * 获取所有启用的搜索引擎列表
     * 按优先级 P0→P1→P2 + 同层权重降序排列
     */
    List<SearchEngineConfig> getEnabledEngines();

    /**
     * 按引擎编码（ANYSEARCH/BOCHA/DOUBAO/TAVILY）获取配置
     * @param engineCode 引擎编码（大小写不敏感）
     */
    Optional<SearchEngineConfig> getEngineByCode(String engineCode);

    /**
     * 获取主引擎配置（根据全局 primaryEngine）
     */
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
}
