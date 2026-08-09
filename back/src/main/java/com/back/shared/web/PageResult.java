package com.back.shared.web;

import lombok.Data;

import java.util.List;

/**
 * 分页结果包装
 */
@Data
public class PageResult<T> {

    private List<T> content;
    private List<T> list;
    private long totalElements;
    private int totalPages;
    private int pageNumber;
    private int pageSize;

    public static <T> PageResult<T> of(List<T> content, long total, int pageNum, int pageSize) {
        PageResult<T> r = new PageResult<>();
        r.content = content;
        r.list = content;
        r.totalElements = total;
        r.pageNumber = pageNum;
        r.pageSize = pageSize;
        r.totalPages = pageSize <= 0 ? 0 : (int) Math.ceil((double) total / pageSize);
        return r;
    }
}
