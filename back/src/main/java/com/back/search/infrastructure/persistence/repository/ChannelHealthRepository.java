package com.back.search.infrastructure.persistence.repository;

import com.back.search.domain.model.ChannelHealth;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.Optional;

/**
 * 渠道健康检测 Repository
 */
@Repository
public interface ChannelHealthRepository extends JpaRepository<ChannelHealth, Long> {

    /** 取某渠道最近一条健康记录 */
    Optional<ChannelHealth> findTopByServiceIdOrderByCheckedAtDesc(Long serviceId);

    /** 取某渠道最近 N 条记录 */
    List<ChannelHealth> findTop100ByServiceIdOrderByCheckedAtDesc(Long serviceId);

    /** 分页查询某渠道历史 */
    Page<ChannelHealth> findByServiceIdOrderByCheckedAtDesc(Long serviceId, Pageable pageable);

    /** 取最近 N 小时内的连续失败次数 */
    @Query("SELECT COUNT(h) FROM ChannelHealth h WHERE h.serviceId = :serviceId " +
           "AND h.checkedAt >= :since AND h.checkResult <> 'SUCCESS' ORDER BY h.checkedAt DESC")
    Long countRecentFails(@Param("serviceId") Long serviceId, @Param("since") OffsetDateTime since);

    /** 清理超过保留天数的历史记录 */
    @Modifying
    @Query("DELETE FROM ChannelHealth h WHERE h.checkedAt < :before")
    int deleteOldRecords(@Param("before") OffsetDateTime before);
}
