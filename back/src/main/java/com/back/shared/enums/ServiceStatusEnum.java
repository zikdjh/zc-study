package com.back.shared.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

/**
 * 渠道/Key 状态枚举
 */
@Getter
@RequiredArgsConstructor
public enum ServiceStatusEnum {

    ENABLED("ENABLED", "已启用"),
    DISABLED_MANUAL("DISABLED_MANUAL", "手动禁用"),
    DISABLED_AUTO("DISABLED_AUTO", "自动禁用（连续失败）"),
    DISABLED_QUOTA("DISABLED_QUOTA", "配额耗尽");

    private final String code;
    private final String displayName;

    public boolean isDisabled() {
        return this != ENABLED;
    }

    public static ServiceStatusEnum fromCode(String code) {
        if (code == null) return null;
        for (ServiceStatusEnum e : values()) {
            if (e.code.equalsIgnoreCase(code)) return e;
        }
        return null;
    }
}
