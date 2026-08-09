package com.back.shared.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

/**
 * 健康检测结果枚举
 */
@Getter
@RequiredArgsConstructor
public enum HealthCheckResultEnum {

    SUCCESS("SUCCESS", "检测成功"),
    FAIL_AUTH("FAIL_AUTH", "鉴权失败（401/403）"),
    FAIL_TIMEOUT("FAIL_TIMEOUT", "请求超时"),
    FAIL_QUOTA("FAIL_QUOTA", "配额耗尽（429）"),
    FAIL_PROTOCOL("FAIL_PROTOCOL", "协议兼容错误"),
    FAIL_NETWORK("FAIL_NETWORK", "网络错误"),
    FAIL_UNKNOWN("FAIL_UNKNOWN", "未知错误");

    private final String code;
    private final String displayName;

    public boolean isSuccess() {
        return this == SUCCESS;
    }

    public static HealthCheckResultEnum fromCode(String code) {
        if (code == null) return FAIL_UNKNOWN;
        for (HealthCheckResultEnum e : values()) {
            if (e.code.equalsIgnoreCase(code)) return e;
        }
        return FAIL_UNKNOWN;
    }
}
