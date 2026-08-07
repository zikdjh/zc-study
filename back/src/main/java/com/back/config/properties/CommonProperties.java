package com.back.config.properties;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;

@Data
@ConfigurationProperties(prefix = "app.common")
public class CommonProperties {

    private Integer vectorDim;

    private String timezone;

    private String locale;
}
