package com.back.storage.domain.model;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.NoArgsConstructor;

import java.io.InputStream;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@EqualsAndHashCode(exclude = "inputStream")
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
