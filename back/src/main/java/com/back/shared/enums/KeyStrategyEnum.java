package com.back.shared.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

/**
 * 多 Key 选择策略
 */
@Getter
@RequiredArgsConstructor
public enum KeyStrategyEnum {

    RANDOM("RANDOM", "随机选择"),
    POLLING("POLLING", "轮询选择");

    private final String code;
    private final String displayName;

    public static KeyStrategyEnum fromCode(String code) {
        if (code == null) return POLLING;
        for (KeyStrategyEnum e : values()) {
            if (e.code.equalsIgnoreCase(code)) return e;
        }
        return POLLING;
    }
}
