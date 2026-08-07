package com.back.config.properties;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;

import java.util.Map;

@Data
@ConfigurationProperties(prefix = "app.storage")
public class StorageProperties {

    private String type;

    private Rustfs rustfs;

    @Data
    public static class Rustfs {
        private String endpoint;
        private String accessKey;
        private String secretKey;
        private String region;
        private Boolean pathStyleAccess;
        private Map<String, String> buckets;
    }
}
