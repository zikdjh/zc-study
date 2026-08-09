package com.back.interfaces.admin.search.dto;

import lombok.Data;

import java.util.List;

/**
 * 批量测试任务提交结果
 */
@Data
public class BatchTestResponse {

    /** 任务 ID（用于进度查询） */
    private String taskId;

    /** 总渠道数 */
    private Integer totalCount;

    /** 本次提交包含的渠道编码列表 */
    private List<String> serviceCodes;

    /** 预计完成秒数（粗略） */
    private Integer estimatedSeconds;
}
