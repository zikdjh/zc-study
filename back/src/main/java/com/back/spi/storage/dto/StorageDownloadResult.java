package com.back.spi.storage.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.io.InputStream;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class StorageDownloadResult {

    private String bucket;

    private String objectKey;

    private InputStream inputStream;

    private Long contentLength;

    private String contentType;

    private String eTag;

    private Long rangeStart;

    private Long rangeEnd;
}
