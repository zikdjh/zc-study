package com.back.interfaces.admin.search.dto;

import lombok.Data;

import java.util.List;

/**
 * 批量测试进度查询结果
 */
@Data
public class BatchTestProgressResponse {

    private String taskId;

    /** PENDING/RUNNING/COMPLETED */
    private String status;

    private Integer totalCount;

    private Integer completedCount;

    private Integer successCount;

    private Integer failCount;

    /** 进度百分比 0-100 */
    private Double progressPercent;

    /** 已完成的结果列表 */
    private List<ChannelTestResult> results;
}
