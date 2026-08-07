package com.back.config.properties;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;

import java.util.Map;

@Data
@ConfigurationProperties(prefix = "app.search")
public class SearchProperties {

    private String routingStrategy;

    private String primaryEngine;

    private CrossValidate crossValidate;

    private Map<String, EngineConfig> engines;

    @Data
    public static class CrossValidate {
        private Boolean enabled;
        private Integer minAgreeCount;
        private Double cosineThreshold;
    }

    @Data
    public static class EngineConfig {
        private Boolean enabled;
        private String baseUrl;
        private String apiKey;
        private String ak;
        private String sk;
    }
}
