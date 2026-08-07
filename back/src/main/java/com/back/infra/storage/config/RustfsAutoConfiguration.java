package com.back.infra.storage.config;

import com.back.config.properties.StorageProperties;
import com.back.infra.storage.rustfs.RustfsTemplate;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnExpression;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;

import jakarta.annotation.PreDestroy;

@Slf4j
@Configuration
@RequiredArgsConstructor
@EnableConfigurationProperties(StorageProperties.class)
@ConditionalOnProperty(prefix = "app.storage", name = "type", havingValue = "rustfs")
@ConditionalOnExpression("!'local'.equals(environment.getProperty('spring.profiles.active'))")
public class RustfsAutoConfiguration {

    private final StorageProperties storageProperties;

    private RustfsTemplate rustfsTemplate;

    @Bean
    public S3Client s3Client() {
        return RustfsTemplate.buildS3Client(storageProperties.getRustfs());
    }

    @Bean
    public S3Presigner s3Presigner() {
        return RustfsTemplate.buildS3Presigner(storageProperties.getRustfs());
    }

    @Bean
    public RustfsTemplate rustfsTemplate(S3Client s3Client, S3Presigner s3Presigner) {
        log.info("Initializing RustfsTemplate with endpoint: {}", storageProperties.getRustfs().getEndpoint());
        this.rustfsTemplate = new RustfsTemplate(s3Client, s3Presigner, storageProperties);
        if (storageProperties.getRustfs().getBuckets() != null) {
            storageProperties.getRustfs().getBuckets().forEach((key, bucket) -> {
                try {
                    if (!this.rustfsTemplate.bucketExists(bucket)) {
                        log.info("Auto-creating bucket: {} ({})", bucket, key);
                        this.rustfsTemplate.createBucket(bucket);
                    }
                } catch (Exception e) {
                    log.warn("Auto-create bucket failed: {} ({}), msg={}", bucket, key, e.getMessage());
                }
            });
        }
        return this.rustfsTemplate;
    }

    @PreDestroy
    public void destroy() {
        if (this.rustfsTemplate != null) {
            this.rustfsTemplate.close();
        }
    }
}
