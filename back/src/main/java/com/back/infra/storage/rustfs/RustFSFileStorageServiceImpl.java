package com.back.infra.storage.rustfs;

import com.back.spi.storage.FileStorageService;
import com.back.spi.storage.dto.*;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnBean;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Service;

import java.io.InputStream;
import java.util.List;

@Slf4j
@Service
@RequiredArgsConstructor
@Profile("!local")
@ConditionalOnBean(RustfsTemplate.class)
public class RustFSFileStorageServiceImpl implements FileStorageService {

    private final RustfsTemplate rustfsTemplate;

    @Override
    public Boolean bucketExists(String bucket) {
        return rustfsTemplate.bucketExists(bucket);
    }

    @Override
    public Boolean createBucket(String bucket) {
        return rustfsTemplate.createBucket(bucket);
    }

    @Override
    public Boolean deleteBucket(String bucket) {
        return rustfsTemplate.deleteBucket(bucket);
    }

    @Override
    public List<String> listBuckets() {
        return rustfsTemplate.listBuckets();
    }

    @Override
    public StorageUploadResult upload(String bucket, String objectKey, InputStream inputStream, Long contentLength, String contentType) {
        log.debug("Upload via RustFS: bucket={}, key={}, size={}", bucket, objectKey, contentLength);
        return rustfsTemplate.upload(bucket, objectKey, inputStream, contentLength, contentType);
    }

    @Override
    public StorageUploadResult upload(String bucket, String objectKey, byte[] content, String contentType) {
        log.debug("Upload bytes via RustFS: bucket={}, key={}, size={}", bucket, objectKey, content.length);
        return rustfsTemplate.upload(bucket, objectKey, content, contentType);
    }

    @Override
    public StorageDownloadResult download(String bucket, String objectKey) {
        log.debug("Download via RustFS: bucket={}, key={}", bucket, objectKey);
        return rustfsTemplate.download(bucket, objectKey);
    }

    @Override
    public StorageDownloadResult downloadRange(String bucket, String objectKey, Long rangeStart, Long rangeEnd) {
        log.debug("Download range via RustFS: bucket={}, key={}, range={}-{}", bucket, objectKey, rangeStart, rangeEnd);
        return rustfsTemplate.downloadRange(bucket, objectKey, rangeStart, rangeEnd);
    }

    @Override
    public Boolean deleteObject(String bucket, String objectKey) {
        log.debug("Delete object via RustFS: bucket={}, key={}", bucket, objectKey);
        return rustfsTemplate.deleteObject(bucket, objectKey);
    }

    @Override
    public Boolean objectExists(String bucket, String objectKey) {
        return rustfsTemplate.objectExists(bucket, objectKey);
    }

    @Override
    public MultipartInitResult initMultipartUpload(String bucket, String objectKey, String contentType) {
        log.debug("Init multipart upload via RustFS: bucket={}, key={}", bucket, objectKey);
        return rustfsTemplate.initMultipartUpload(bucket, objectKey, contentType);
    }

    @Override
    public MultipartPartResult uploadPart(String bucket, String objectKey, String uploadId, Integer partNumber,
                                        InputStream inputStream, Long partSize) {
        log.debug("Upload part via RustFS: bucket={}, key={}, part={}", bucket, objectKey, partNumber);
        return rustfsTemplate.uploadPart(bucket, objectKey, uploadId, partNumber, inputStream, partSize);
    }

    @Override
    public StorageUploadResult completeMultipartUpload(String bucket, String objectKey, String uploadId,
                                                List<MultipartPartResult> parts) {
        log.info("Complete multipart upload via RustFS: bucket={}, key={}, parts={}", bucket, objectKey, parts.size());
        return rustfsTemplate.completeMultipartUpload(bucket, objectKey, uploadId, parts);
    }

    @Override
    public Boolean abortMultipartUpload(String bucket, String objectKey, String uploadId) {
        log.warn("Abort multipart upload via RustFS: bucket={}, key={}", bucket, objectKey);
        return rustfsTemplate.abortMultipartUpload(bucket, objectKey, uploadId);
    }

    @Override
    public List<Integer> listUploadedParts(String bucket, String objectKey, String uploadId) {
        return rustfsTemplate.listUploadedParts(bucket, objectKey, uploadId);
    }

    @Override
    public String generatePresignedUploadUrl(String bucket, String objectKey, Long expireSeconds) {
        return rustfsTemplate.generatePresignedUploadUrl(bucket, objectKey, expireSeconds);
    }

    @Override
    public String generatePresignedDownloadUrl(String bucket, String objectKey, Long expireSeconds) {
        return rustfsTemplate.generatePresignedDownloadUrl(bucket, objectKey, expireSeconds);
    }
}
