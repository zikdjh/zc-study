package com.back;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;
import org.springframework.data.jpa.repository.config.EnableJpaAuditing;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.scheduling.annotation.EnableAsync;
import org.springframework.scheduling.annotation.EnableScheduling;

/**
 * 后端启动类
 *
 * <p>硬约束：所有 API Key 通过环境变量注入，严禁硬编码
 */
@SpringBootApplication
@ConfigurationPropertiesScan(basePackages = "com.back.config.properties")
@EnableJpaRepositories(basePackages = "com.back.search.infrastructure.persistence.repository")
@EnableJpaAuditing
@EnableScheduling
@EnableAsync
public class BackApplication {

    public static void main(String[] args) {
        SpringApplication.run(BackApplication.class, args);
    }
}
