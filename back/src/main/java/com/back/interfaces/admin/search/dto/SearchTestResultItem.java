package com.back.interfaces.admin.search.dto;

import lombok.Data;

/** 管理端搜索测试返回的完整结果项。 */
@Data
public class SearchTestResultItem {

    private Integer rank;
    private String title;
    private String url;
    private String source;
    private String snippet;
    private String fullContent;
    private String publishedAt;
    private String author;
    private Double score;
}
