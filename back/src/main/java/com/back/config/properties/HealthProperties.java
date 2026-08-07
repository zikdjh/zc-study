package com.back.config.properties;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;

@Data
@ConfigurationProperties(prefix = "app.health")
public class HealthProperties {

    private Boolean checkEnabled;

    private Integer intervalMinutes;

    private Integer concurrency;

    private Integer failThreshold;

    private Integer llmPingMaxTokens;

    private Integer searchTestNum;

    private Integer retainDays;
}
