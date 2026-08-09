package com.back.shared.web;

import lombok.Data;

/**
 * 后端 API 的唯一响应包装。
 *
 * <p>所有 HTTP 接口均返回 {@code code}、{@code message}、{@code data} 和 {@code timestamp}。
 * 业务结果放在 {@code data}，业务异常由全局异常处理器转换为同一结构。</p>
 */
@Data
public class ApiResponse<T> {

    public static final int SUCCESS = 0;
    public static final int INTERNAL_ERROR = 500;

    private int code;
    private String message;
    private T data;
    private Long timestamp = System.currentTimeMillis();

    public static <T> ApiResponse<T> success() {
        return build(SUCCESS, "success", null);
    }

    public static <T> ApiResponse<T> success(T data) {
        return build(SUCCESS, "success", data);
    }

    public static <T> ApiResponse<T> failure(String message) {
        return build(INTERNAL_ERROR, message, null);
    }

    public static <T> ApiResponse<T> failure(int code, String message) {
        return build(code, message, null);
    }

    private static <T> ApiResponse<T> build(int code, String message, T data) {
        ApiResponse<T> response = new ApiResponse<>();
        response.code = code;
        response.message = message;
        response.data = data;
        return response;
    }
}
