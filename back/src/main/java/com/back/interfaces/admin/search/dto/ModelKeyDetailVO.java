package com.back.interfaces.admin.search.dto;

import com.back.shared.util.DesensitizeUtil;
import lombok.Data;

import java.time.OffsetDateTime;

/**
 * API Key 明细响应 DTO（脱敏显示）
 */
@Data
public class ModelKeyDetailVO {

    private Long id;

    private Long serviceId;

    private String keyLabel;

    /** 脱敏后的 Key：sk-****1234 或 ENC:****abcd */
    private String apiKeyMasked;

    private String keyStatus;

    private Long quotaUsed;

    private Long quotaLimit;

    private OffsetDateTime lastUsedAt;

    private OffsetDateTime lastFailAt;

    private Integer failCount;

    private OffsetDateTime createdAt;

    private OffsetDateTime updatedAt;

    public void setApiKeyCipherRaw(String cipher) {
        this.apiKeyMasked = DesensitizeUtil.maskKey(cipher);
    }
}
