package com.back.interfaces.admin.search.dto;

import com.back.shared.enums.HealthCheckResultEnum;
import lombok.Data;

import java.time.OffsetDateTime;
import java.util.List;

/**
 * 单通道连通性测试结果 DTO
 */
@Data
public class ChannelTestResult {

    /** 服务编码 */
    private String serviceCode;

    /** 显示名称 */
    private String serviceName;

    /** 成功/失败枚举 */
    private HealthCheckResultEnum result;

    /** 耗时毫秒 */
    private Long latencyMs;

    /** 详细信息（错误信息或成功摘要） */
    private String message;

    /** 实际提交给上游搜索引擎的测试关键词 */
    private String query;

    /** 从上游响应中解析出的结果数量 */
    private Integer resultCount;

    /** 前三条结果标题，用于管理端确认检索确实生效 */
    private List<String> sampleTitles;

    /** 本次实际返回的完整搜索结果 */
    private List<SearchTestResultItem> results;

    /** 测试时间 */
    private OffsetDateTime testedAt = OffsetDateTime.now();

    public static ChannelTestResult success(String serviceCode, String serviceName, long latencyMs) {
        ChannelTestResult r = new ChannelTestResult();
        r.serviceCode = serviceCode;
        r.serviceName = serviceName;
        r.result = HealthCheckResultEnum.SUCCESS;
        r.latencyMs = latencyMs;
        r.message = "连通性测试通过";
        return r;
    }

    public static ChannelTestResult fail(String serviceCode, String serviceName,
                                         HealthCheckResultEnum result, String message) {
        ChannelTestResult r = new ChannelTestResult();
        r.serviceCode = serviceCode;
        r.serviceName = serviceName;
        r.result = result == null ? HealthCheckResultEnum.FAIL_UNKNOWN : result;
        r.message = message;
        return r;
    }
}
