package com.back.repository.gateway;

import com.back.entity.gateway.SearchGlobalConfig;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * 搜索全局配置 Repository（单例表）
 */
@Repository
public interface SearchGlobalConfigRepository extends JpaRepository<SearchGlobalConfig, Long> {

    /**
     * 取单例记录（id=1）
     */
    default SearchGlobalConfig getSingleton() {
        return findById(SearchGlobalConfig.SINGLETON_ID).orElseGet(() -> {
            SearchGlobalConfig cfg = new SearchGlobalConfig();
            cfg.setId(SearchGlobalConfig.SINGLETON_ID);
            return cfg;
        });
    }
}
