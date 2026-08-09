package com.back.shared.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

/**
 * 渠道优先级枚举
 */
@Getter
@RequiredArgsConstructor
public enum PriorityEnum {

    P0("P0", 0, "主力渠道"),
    P1("P1", 1, "备用渠道"),
    P2("P2", 2, "兜底渠道");

    private final String code;
    private final int order;
    private final String displayName;

    public static PriorityEnum fromCode(String code) {
        if (code == null) return P1;
        for (PriorityEnum e : values()) {
            if (e.code.equalsIgnoreCase(code)) return e;
        }
        return P1;
    }

    public static int compare(PriorityEnum a, PriorityEnum b) {
        return Integer.compare(a.order, b.order);
    }
}
