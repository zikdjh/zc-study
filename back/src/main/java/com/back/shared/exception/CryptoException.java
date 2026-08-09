package com.back.shared.exception;

/**
 * API Key 加密/解密异常
 */
public class CryptoException extends ConfigException {

    public CryptoException(String message) {
        super("CRYPTO_ERROR", message);
    }

    public CryptoException(String message, Throwable cause) {
        super("CRYPTO_ERROR", message, cause);
    }
}
