package com.back.config.properties;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;

@Data
@ConfigurationProperties(prefix = "app.jwt")
public class JwtProperties {

    private String secret;

    private Integer accessTokenExpireMinutes;

    private Integer refreshTokenExpireDays;

    private String issuer;
}
