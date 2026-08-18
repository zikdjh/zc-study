package com.back.search.infrastructure.persistence.repository;

import com.back.search.domain.model.ModelService;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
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

    /** 查询所有启用的搜索引擎（service_group='SEARCH' and status='ENABLED'） */
    @Query("SELECT m FROM ModelService m WHERE m.serviceGroup = 'SEARCH' AND m.protocol IN ('ANYSEARCH','TAVILY','EXA','QUERIT','FIRECRAWL','DOUBAO','SEARXNG') AND m.status = 'ENABLED' ORDER BY " +
           "CASE m.priority WHEN 'P0' THEN 0 WHEN 'P1' THEN 1 WHEN 'P2' THEN 2 ELSE 3 END, m.weight DESC")
    List<ModelService> findEnabledSearchEngines();

    /** 按协议类型查询搜索引擎（启用） */
    @Query("SELECT m FROM ModelService m WHERE m.serviceGroup = 'SEARCH' AND m.protocol IN ('ANYSEARCH','TAVILY','EXA','QUERIT','FIRECRAWL','DOUBAO','SEARXNG') AND m.protocol = :protocol AND m.status = 'ENABLED'")
    Optional<ModelService> findEnabledSearchByProtocol(@Param("protocol") String protocol);

    /** 按协议类型查询（含禁用，供管理端） */
    @Query("SELECT m FROM ModelService m WHERE m.serviceGroup = 'SEARCH' AND m.protocol IN ('ANYSEARCH','TAVILY','EXA','QUERIT','FIRECRAWL','DOUBAO','SEARXNG') AND m.protocol = :protocol")
    Optional<ModelService> findSearchByProtocol(@Param("protocol") String protocol);

    List<ModelService> findByServiceGroupAndStatus(String serviceGroup, String status);

    boolean existsByServiceCode(String serviceCode);

    /** 管理端搜索引擎分页（keyword 模糊匹配 service_code / service_name / protocol） */
    @Query("SELECT m FROM ModelService m WHERE m.serviceGroup = 'SEARCH' " +
           "AND m.protocol IN ('ANYSEARCH','TAVILY','EXA','QUERIT','FIRECRAWL','DOUBAO','SEARXNG') " +
           "AND (:keyword IS NULL OR :keyword = '' OR " +
           "     LOWER(m.serviceCode) LIKE LOWER(CONCAT('%', :keyword, '%')) OR " +
           "     LOWER(m.serviceName) LIKE LOWER(CONCAT('%', :keyword, '%')) OR " +
           "     LOWER(m.protocol) LIKE LOWER(CONCAT('%', :keyword, '%'))) " +
           "AND (:status IS NULL OR :status = '' OR m.status = :status) " +
           "ORDER BY m.id DESC")
    Page<ModelService> pageSearchEngines(@Param("keyword") String keyword,
                                         @Param("status") String status,
                                         Pageable pageable);

    /** 所有需要定时健康检测的渠道（状态启用，service_group 可配置） */
    @Query("SELECT m FROM ModelService m WHERE m.serviceGroup = 'SEARCH' AND m.protocol IN ('ANYSEARCH','TAVILY','EXA','QUERIT','FIRECRAWL','DOUBAO','SEARXNG') AND m.status = 'ENABLED' AND m.autoBan = TRUE")
    List<ModelService> findAutoCheckCandidates();
}
