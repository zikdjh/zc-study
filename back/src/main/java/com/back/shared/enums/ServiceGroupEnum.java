package com.back.shared.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

/**
 * 模型服务分组枚举
 */
@Getter
@RequiredArgsConstructor
public enum ServiceGroupEnum {

    LLM("LLM", "大语言模型"),
    EMBEDDING("EMBEDDING", "向量模型"),
    SEARCH("SEARCH", "搜索引擎"),
    IMAGE("IMAGE", "图像模型"),
    AUDIO("AUDIO", "音频模型"),
    RERANK("RERANK", "重排序模型");

    private final String code;
    private final String displayName;

    public static ServiceGroupEnum fromCode(String code) {
        if (code == null) return null;
        for (ServiceGroupEnum e : values()) {
            if (e.code.equalsIgnoreCase(code)) return e;
        }
        return null;
    }
}
