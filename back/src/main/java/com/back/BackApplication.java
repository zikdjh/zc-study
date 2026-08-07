package com.back;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan(basePackages = "com.back.config.properties")
public class BackApplication {
    static void main(String[] args) {
        SpringApplication.run(BackApplication.class, args);
    }
}
