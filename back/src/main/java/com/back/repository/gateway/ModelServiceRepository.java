package com.back.repository.gateway;

import com.back.entity.gateway.ModelService;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

/**
 * 模型服务渠道配置 Repository
 */
@Repository
public interface ModelServiceRepository extends JpaRepository<ModelService, Long> {

    Optional<ModelService> findByServiceCode(String serviceCode);

    List<ModelService> findByServiceGroup(String serviceGroup);

    /**
     * 查询所有启用的搜索引擎（service_group='SEARCH' and status='ENABLED'）
     */
    @Query("SELECT m FROM ModelService m WHERE m.serviceGroup = 'SEARCH' AND m.status = 'ENABLED' ORDER BY " +
           "CASE m.priority WHEN 'P0' THEN 0 WHEN 'P1' THEN 1 WHEN 'P2' THEN 2 ELSE 3 END, m.weight DESC")
    List<ModelService> findEnabledSearchEngines();

    /**
     * 按协议类型查询搜索引擎
     */
    @Query("SELECT m FROM ModelService m WHERE m.serviceGroup = 'SEARCH' AND m.protocol = :protocol AND m.status = 'ENABLED'")
    Optional<ModelService> findEnabledSearchByProtocol(@Param("protocol") String protocol);

    List<ModelService> findByServiceGroupAndStatus(String serviceGroup, String status);

    boolean existsByServiceCode(String serviceCode);
}
