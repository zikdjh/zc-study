package com.back.shared.exception;

/**
 * 渠道/Key 未找到异常
 */
public class ChannelNotFoundException extends ConfigException {

    public ChannelNotFoundException(String serviceCode) {
        super("CHANNEL_NOT_FOUND", "渠道不存在：" + serviceCode);
    }

    public ChannelNotFoundException(Long serviceId) {
        super("CHANNEL_NOT_FOUND", "渠道不存在，ID=" + serviceId);
    }
}
