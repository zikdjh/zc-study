package com.back.shared.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

/**
 * 搜索标签枚举（对应 AnySearch 等引擎的 tag 参数）
 * 注意：AnySearch 的 academic.paper 标签已废弃，使用时由适配器自动剔除
 */
@Getter
@RequiredArgsConstructor
public enum SearchTagEnum {

    GENERAL("general", "通用搜索"),
    ACADEMIC("academic", "学术搜索"),
    NEWS("news", "新闻资讯"),
    TUTORIAL("tutorial", "教程指南"),
    CODE_REPO("code_repo", "代码仓库"),
    DOCUMENTATION("documentation", "官方文档"),
    FINANCE("finance", "财经资讯"),
    LEGAL("legal", "法律搜索"),
    SECURITY("security", "安全资讯");

    private final String code;
    private final String displayName;

    public static SearchTagEnum fromCode(String code) {
        if (code == null) return GENERAL;
        for (SearchTagEnum e : values()) {
            if (e.code.equalsIgnoreCase(code)) return e;
        }
        return GENERAL;
    }
}
