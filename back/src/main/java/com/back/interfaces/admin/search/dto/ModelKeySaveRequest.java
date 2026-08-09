package com.back.interfaces.admin.search.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import lombok.Data;

/**
 * 新增 API Key 请求 DTO
 */
@Data
public class ModelKeySaveRequest {

    private Long id;

    @NotNull(message = "渠道ID不能为空")
    private Long serviceId;

    @Size(max = 64, message = "Key标签最大64字符")
    private String keyLabel;

    /**
     * 新增时：明文 API Key（后端加密后保存）
     * 更新时：为空表示不修改，有值则重新加密
     */
    @NotBlank(message = "API Key不能为空", groups = CreateKey.class)
    private String apiKeyPlain;

    private String keyStatus = "ENABLED";

    private Long quotaLimit;

    /** 校验分组：新增 Key */
    public interface CreateKey {}
}
