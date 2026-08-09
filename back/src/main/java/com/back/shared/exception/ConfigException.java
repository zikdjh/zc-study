package com.back.shared.exception;

/**
 * 配置相关业务异常基类
 */
public class ConfigException extends RuntimeException {

    private final String errorCode;

    public ConfigException(String message) {
        super(message);
        this.errorCode = "CONFIG_ERROR";
    }

    public ConfigException(String errorCode, String message) {
        super(message);
        this.errorCode = errorCode;
    }

    public ConfigException(String errorCode, String message, Throwable cause) {
        super(message, cause);
        this.errorCode = errorCode;
    }

    public String getErrorCode() {
        return errorCode;
    }

    /** 兼容业务层和测试中使用的简短错误码访问器。 */
    public String getCode() {
        return errorCode;
    }
}
