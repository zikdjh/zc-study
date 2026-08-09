package com.back.shared.util;

/**
 * 脱敏工具类
 */
public final class DesensitizeUtil {

    private DesensitizeUtil() {}

    /**
     * Key 脱敏：前 2 + **** + 后 4
     */
    public static String maskKey(String key) {
        if (key == null || key.isEmpty()) return "";
        if (key.startsWith("ENC:")) {
            String rest = key.substring(4);
            return "ENC:" + maskPlain(rest);
        }
        return maskPlain(key);
    }

    private static String maskPlain(String s) {
        if (s.length() <= 6) return "****";
        return s.substring(0, 2) + "****" + s.substring(s.length() - 4);
    }

    /**
     * 手机号脱敏
     */
    public static String maskPhone(String phone) {
        if (phone == null || phone.length() < 7) return phone;
        return phone.substring(0, 3) + "****" + phone.substring(phone.length() - 4);
    }

    /**
     * 邮箱脱敏
     */
    public static String maskEmail(String email) {
        if (email == null || !email.contains("@")) return email;
        int at = email.indexOf('@');
        String user = email.substring(0, at);
        String domain = email.substring(at);
        if (user.length() <= 2) return "**" + domain;
        return user.substring(0, 1) + "***" + user.substring(user.length() - 1) + domain;
    }
}
