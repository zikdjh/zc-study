package com.back.search.infrastructure.persistence.repository;

import com.back.search.domain.model.ModelKey;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;

/**
 * 多 Key 明细 Repository
 */
@Repository
public interface ModelKeyRepository extends JpaRepository<ModelKey, Long> {

    List<ModelKey> findByServiceId(Long serviceId);

    List<ModelKey> findByServiceIdAndKeyStatus(Long serviceId, String keyStatus);

    /** 统计某渠道 Key 总数 */
    long countByServiceId(Long serviceId);

    /** 统计某渠道启用 Key 数量 */
    long countByServiceIdAndKeyStatus(Long serviceId, String keyStatus);

    /** 删除渠道下所有 Key（渠道删除时调用） */
    @Modifying
    @Query("DELETE FROM ModelKey k WHERE k.serviceId = :serviceId")
    int deleteAllByServiceId(@Param("serviceId") Long serviceId);
}
