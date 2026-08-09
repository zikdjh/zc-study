package com.back.shared.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

import java.util.Arrays;
import java.util.List;

/**
 * 学习资源类型枚举
 * 约束：仅限 doc/mindmap/quiz/reading/code 五类
 */
@Getter
@RequiredArgsConstructor
public enum ResourceTypeEnum {

    DOC("doc", "文档资料", Arrays.asList("ANYSEARCH", "DOUBAO")),
    MINDMAP("mindmap", "思维导图", Arrays.asList("ANYSEARCH", "DOUBAO")),
    QUIZ("quiz", "习题测验", Arrays.asList("DOUBAO", "TAVILY")),
    READING("reading", "阅读材料", Arrays.asList("DOUBAO", "TAVILY")),
    CODE("code", "代码示例", Arrays.asList("ANYSEARCH", "DOUBAO"));

    private final String code;
    private final String displayName;

    /**
     * 该资源类型推荐的搜索引擎编码列表（按优先级排序）
     * 路由策略 AGENT_DIRECTED 时用于选主引擎的补充
     */
    private final List<String> preferredEngines;

    public static ResourceTypeEnum fromCode(String code) {
        if (code == null) return DOC;
        for (ResourceTypeEnum e : values()) {
            if (e.code.equalsIgnoreCase(code)) return e;
        }
        return DOC;
    }

    /**
     * 判断某引擎是否推荐用于该资源类型
     */
    public boolean isEnginePreferred(String engineCode) {
        if (engineCode == null || preferredEngines == null) return false;
        return preferredEngines.stream().anyMatch(e -> e.equalsIgnoreCase(engineCode));
    }
}
