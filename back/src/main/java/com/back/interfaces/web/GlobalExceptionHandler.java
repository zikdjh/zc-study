package com.back.interfaces.admin.search;

import com.back.shared.exception.ChannelNotFoundException;
import com.back.shared.exception.ConfigException;
import com.back.shared.exception.CryptoException;
import com.back.shared.web.ApiResponse;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.FieldError;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.stream.Collectors;

/**
 * 全局异常处理器（管理端 API）
 */
@Slf4j
@RestControllerAdvice(basePackages = "com.back.interfaces")
public class GlobalExceptionHandler {

    @ExceptionHandler(ChannelNotFoundException.class)
    @ResponseStatus(HttpStatus.NOT_FOUND)
    public ApiResponse<Void> handleChannelNotFound(ChannelNotFoundException ex) {
        log.warn("[API] 渠道不存在：{}", ex.getMessage());
        return ApiResponse.failure(404, ex.getMessage());
    }

    @ExceptionHandler(ConfigException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public ApiResponse<Void> handleConfig(ConfigException ex) {
        log.warn("[API] 配置异常 code={}, msg={}", ex.getErrorCode(), ex.getMessage());
        return ApiResponse.failure(400, ex.getMessage());
    }

    @ExceptionHandler(CryptoException.class)
    @ResponseStatus(HttpStatus.INTERNAL_SERVER_ERROR)
    public ApiResponse<Void> handleCrypto(CryptoException ex) {
        log.error("[API] 加解密失败：{}", ex.getMessage(), ex);
        return ApiResponse.failure(500, "敏感字段加解密失败");
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public ApiResponse<Void> handleValid(MethodArgumentNotValidException ex) {
        String msg = ex.getBindingResult().getFieldErrors().stream()
                .map(FieldError::getDefaultMessage)
                .collect(Collectors.joining("; "));
        return ApiResponse.failure(400, msg);
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public ApiResponse<Void> handleBody(HttpMessageNotReadableException ex) {
        return ApiResponse.failure(400, "请求体解析失败：" + ex.getMessage());
    }

    @ExceptionHandler(IllegalArgumentException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public ApiResponse<Void> handleIllegal(IllegalArgumentException ex) {
        return ApiResponse.failure(400, ex.getMessage());
    }

    @ExceptionHandler(Exception.class)
    @ResponseStatus(HttpStatus.INTERNAL_SERVER_ERROR)
    public ApiResponse<Void> handleOther(Exception ex) {
        log.error("[API] 未处理异常：{}", ex.getMessage(), ex);
        return ApiResponse.failure(500, "服务器内部错误");
    }
}
