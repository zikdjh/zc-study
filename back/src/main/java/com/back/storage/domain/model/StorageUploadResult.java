package com.back.storage.domain.model;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class StorageUploadResult {

    private String bucket;

    private String objectKey;

    private String eTag;

    private Long size;

    private String contentType;

    private String fileUrl;

    private Boolean multipart;

    private Integer partCount;
}
