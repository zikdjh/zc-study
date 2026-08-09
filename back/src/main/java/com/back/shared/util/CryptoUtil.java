package com.back.shared.util;

import com.back.shared.constants.GatewayConstants;
import com.back.shared.exception.CryptoException;
import jakarta.annotation.PostConstruct;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.Base64;

/**
 * API Key AES-256-GCM 加解密工具
 *
 * <p>密钥通过环境变量 APP_CRYPTO_MASTER_KEY 注入（32 字节 Base64）；
 * 开发期如未配置，则使用内置开发密钥（仅用于本地开发，严禁生产）。
 *
 * <p>约定：加密后密文 = Base64(nonce[12] + ciphertext[*] + tag[16])，带 ENC: 前缀
 */
@Slf4j
@Component
public class CryptoUtil {

    private static final String ALGO = "AES/GCM/NoPadding";
    private static final int NONCE_LEN = 12;
    private static final int TAG_LEN = 128;
    private static final int KEY_LEN = 32;

    /** 开发期内置默认密钥（仅本地开发用） */
    private static final String DEV_DEFAULT_KEY_B64 = "ZGV2LWlubGluZS1rZXktZm9yLWxvY2FsLXRlc3Q=";

    @Value("${app.crypto.master-key:}")
    private String masterKeyB64;

    private SecretKeySpec secretKey;

    @PostConstruct
    public void init() {
        String b64 = (masterKeyB64 == null || masterKeyB64.isBlank())
                ? DEV_DEFAULT_KEY_B64 : masterKeyB64;
        try {
            byte[] keyBytes = Base64.getDecoder().decode(b64);
            if (keyBytes.length != KEY_LEN) {
                byte[] padded = new byte[KEY_LEN];
                System.arraycopy(keyBytes, 0, padded, 0, Math.min(keyBytes.length, KEY_LEN));
                keyBytes = padded;
            }
            this.secretKey = new SecretKeySpec(keyBytes, "AES");
            if (DEV_DEFAULT_KEY_B64.equals(b64)) {
                log.warn("[CryptoUtil] 使用开发内置默认密钥！生产环境必须通过 APP_CRYPTO_MASTER_KEY 注入");
            } else {
                log.info("[CryptoUtil] MasterKey 加载完成，密钥长度={} bytes", keyBytes.length);
            }
        } catch (Exception ex) {
            throw new CryptoException("MasterKey 初始化失败", ex);
        }
    }

    /**
     * 加密明文，返回 ENC:Base64(...)
     */
    public String encrypt(String plain) {
        if (plain == null) return null;
        try {
            byte[] nonce = new byte[NONCE_LEN];
            new SecureRandom().nextBytes(nonce);
            Cipher cipher = Cipher.getInstance(ALGO);
            cipher.init(Cipher.ENCRYPT_MODE, secretKey, new GCMParameterSpec(TAG_LEN, nonce));
            byte[] cipherText = cipher.doFinal(plain.getBytes(StandardCharsets.UTF_8));
            byte[] out = new byte[NONCE_LEN + cipherText.length];
            System.arraycopy(nonce, 0, out, 0, NONCE_LEN);
            System.arraycopy(cipherText, 0, out, NONCE_LEN, cipherText.length);
            return GatewayConstants.ENC_PREFIX + Base64.getEncoder().encodeToString(out);
        } catch (Exception ex) {
            throw new CryptoException("AES-GCM 加密失败", ex);
        }
    }

    /**
     * 解密密文（ENC: 前缀或纯密文皆可）
     */
    public String decrypt(String cipherOrPlain) {
        if (cipherOrPlain == null) return null;
        String raw = cipherOrPlain;
        if (raw.startsWith(GatewayConstants.ENC_PREFIX)) {
            raw = raw.substring(GatewayConstants.ENC_PREFIX.length());
        } else {
            // 非 ENC: 前缀视为开发期明文，直接返回
            return cipherOrPlain;
        }
        try {
            byte[] in = Base64.getDecoder().decode(raw);
            if (in.length < NONCE_LEN + 16) {
                throw new CryptoException("密文格式非法（长度不足）");
            }
            byte[] nonce = new byte[NONCE_LEN];
            System.arraycopy(in, 0, nonce, 0, NONCE_LEN);
            byte[] ct = new byte[in.length - NONCE_LEN];
            System.arraycopy(in, NONCE_LEN, ct, 0, ct.length);
            Cipher cipher = Cipher.getInstance(ALGO);
            cipher.init(Cipher.DECRYPT_MODE, secretKey, new GCMParameterSpec(TAG_LEN, nonce));
            return new String(cipher.doFinal(ct), StandardCharsets.UTF_8);
        } catch (CryptoException ce) {
            throw ce;
        } catch (Exception ex) {
            throw new CryptoException("AES-GCM 解密失败", ex);
        }
    }

    /**
     * 判断是否为加密值（ENC: 前缀）
     */
    public static boolean isEncrypted(String value) {
        return value != null && value.startsWith(GatewayConstants.ENC_PREFIX);
    }
}
