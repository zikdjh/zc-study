package com.back.shared.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

/**
 * 搜索路由策略枚举
 */
@Getter
@RequiredArgsConstructor
public enum SearchRoutingStrategyEnum {

    AGENT_DIRECTED("AGENT_DIRECTED", "Agent 定向（默认仅主引擎，其他需显式覆盖）"),
    PRIMARY_ONLY("PRIMARY_ONLY", "仅主引擎"),
    ROUND_ROBIN("ROUND_ROBIN", "启用引擎间轮询"),
    WEIGHTED("WEIGHTED", "启用引擎按权重随机");

    private final String code;
    private final String displayName;

    public static SearchRoutingStrategyEnum fromCode(String code) {
        if (code == null) return AGENT_DIRECTED;
        for (SearchRoutingStrategyEnum e : values()) {
            if (e.code.equalsIgnoreCase(code)) return e;
        }
        return AGENT_DIRECTED;
    }
}
