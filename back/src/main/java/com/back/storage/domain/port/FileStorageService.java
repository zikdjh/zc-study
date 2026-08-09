package com.back.storage.domain.port;

import com.back.storage.domain.model.*;

import java.io.InputStream;
import java.util.List;

public interface FileStorageService {

    // ========== 存储桶操作 ==========

    Boolean bucketExists(String bucket);

    Boolean createBucket(String bucket);

    Boolean deleteBucket(String bucket);

    List<String> listBuckets();

    // ========== 简单上传/下载 ==========

    StorageUploadResult upload(String bucket, String objectKey, InputStream inputStream, Long contentLength, String contentType);

    StorageUploadResult upload(String bucket, String objectKey, byte[] content, String contentType);

    StorageDownloadResult download(String bucket, String objectKey);

    StorageDownloadResult downloadRange(String bucket, String objectKey, Long rangeStart, Long rangeEnd);

    Boolean deleteObject(String bucket, String objectKey);

    Boolean objectExists(String bucket, String objectKey);

    // ========== 分片上传 ==========

    MultipartInitResult initMultipartUpload(String bucket, String objectKey, String contentType);

    MultipartPartResult uploadPart(String bucket, String objectKey, String uploadId, Integer partNumber,
                                   InputStream inputStream, Long partSize);

    StorageUploadResult completeMultipartUpload(String bucket, String objectKey, String uploadId,
                                                List<MultipartPartResult> parts);

    Boolean abortMultipartUpload(String bucket, String objectKey, String uploadId);

    List<Integer> listUploadedParts(String bucket, String objectKey, String uploadId);

    // ========== 预签名 URL ==========

    String generatePresignedUploadUrl(String bucket, String objectKey, Long expireSeconds);

    String generatePresignedDownloadUrl(String bucket, String objectKey, Long expireSeconds);
}
