package com.back.repository.gateway;

import com.back.entity.gateway.ModelKey;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

/**
 * 多 Key 明细 Repository
 */
@Repository
public interface ModelKeyRepository extends JpaRepository<ModelKey, Long> {

    List<ModelKey> findByServiceId(Long serviceId);

    List<ModelKey> findByServiceIdAndKeyStatus(Long serviceId, String keyStatus);
}
