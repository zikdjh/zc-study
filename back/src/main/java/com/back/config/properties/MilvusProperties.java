package com.back.config.properties;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;

@Data
@ConfigurationProperties(prefix = "app.milvus")
public class MilvusProperties {

    private String host;

    private Integer port;

    private String username;

    private String password;

    private Collection collection;

    private Integer vectorDim;

    private String indexType;

    private String metricType;

    private Integer nlist;

    private Integer nprobe;

    @Data
    public static class Collection {
        private String studentProfile;
        private String knowledgePoint;
        private String resource;
    }
}
