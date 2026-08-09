package com.back.storage.infrastructure.rustfs;

import com.back.config.properties.StorageProperties;
import com.back.storage.domain.model.*;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import software.amazon.awssdk.awscore.exception.AwsServiceException;
import software.amazon.awssdk.core.ResponseInputStream;
import software.amazon.awssdk.core.sync.RequestBody;
import software.amazon.awssdk.http.apache.ApacheHttpClient;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.S3Configuration;
import software.amazon.awssdk.services.s3.model.*;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;
import software.amazon.awssdk.services.s3.presigner.model.GetObjectPresignRequest;
import software.amazon.awssdk.services.s3.presigner.model.PutObjectPresignRequest;

import java.io.ByteArrayInputStream;
import java.io.InputStream;
import java.net.URI;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.stream.Collectors;

@Slf4j
@RequiredArgsConstructor
public class RustfsTemplate {

    private final S3Client s3Client;
    private final S3Presigner s3Presigner;
    private final StorageProperties storageProperties;

    public static S3Client buildS3Client(StorageProperties.Rustfs rustfs) {
        return S3Client.builder()
                .endpointOverride(URI.create(rustfs.getEndpoint()))
                .region(Region.of(rustfs.getRegion()))
                .credentialsProvider(() -> software.amazon.awssdk.auth.credentials.AwsBasicCredentials.create(
                        rustfs.getAccessKey(), rustfs.getSecretKey()))
                .serviceConfiguration(cfg -> cfg.pathStyleAccessEnabled(rustfs.getPathStyleAccess()))
                .httpClientBuilder(ApacheHttpClient.builder())
                .build();
    }

    public static S3Presigner buildS3Presigner(StorageProperties.Rustfs rustfs) {
        S3Presigner.Builder builder = S3Presigner.builder()
                .endpointOverride(URI.create(rustfs.getEndpoint()))
                .region(Region.of(rustfs.getRegion()))
                .credentialsProvider(() -> software.amazon.awssdk.auth.credentials.AwsBasicCredentials.create(
                        rustfs.getAccessKey(), rustfs.getSecretKey()));
        if (Boolean.TRUE.equals(rustfs.getPathStyleAccess())) {
            builder.serviceConfiguration(S3Configuration.builder()
                    .pathStyleAccessEnabled(true)
                    .build());
        }
        return builder.build();
    }

    private StorageProperties.Rustfs rustfs() {
        return storageProperties.getRustfs();
    }

    private String buildFileUrl(String bucket, String objectKey) {
        StorageProperties.Rustfs r = rustfs();
        String encodedKey = Arrays.stream(objectKey.split("/", -1))
                .map(s -> URLEncoder.encode(s, StandardCharsets.UTF_8))
                .collect(Collectors.joining("/"));
        if (r.getPathStyleAccess()) {
            return r.getEndpoint() + "/" + bucket + "/" + encodedKey;
        }
        String host = r.getEndpoint().replace("http://", "").replace("https://", "");
        String scheme = r.getEndpoint().startsWith("https") ? "https://" : "http://";
        return scheme + bucket + "." + host + "/" + encodedKey;
    }

    // ========== 存储桶操作 ==========

    public Boolean bucketExists(String bucket) {
        try {
            HeadBucketRequest request = HeadBucketRequest.builder().bucket(bucket).build();
            s3Client.headBucket(request);
            return true;
        } catch (NoSuchBucketException e) {
            return false;
        } catch (AwsServiceException e) {
            if (e.statusCode() == 404) {
                return false;
            }
            log.warn("Check bucket exists failed: bucket={}, code={}, msg={}", bucket, e.statusCode(), e.getMessage());
            throw e;
        }
    }

    public Boolean createBucket(String bucket) {
        try {
            if (Boolean.TRUE.equals(bucketExists(bucket))) {
                log.info("Bucket already exists: {}", bucket);
                return true;
            }
            CreateBucketRequest request = CreateBucketRequest.builder().bucket(bucket).build();
            s3Client.createBucket(request);
            log.info("Bucket created: {}", bucket);
            return true;
        } catch (BucketAlreadyOwnedByYouException | BucketAlreadyExistsException e) {
            log.info("Bucket already exists (conflict): {}", bucket);
            return true;
        } catch (AwsServiceException e) {
            log.error("Create bucket failed: bucket={}, code={}, msg={}", bucket, e.statusCode(), e.getMessage());
            throw new RuntimeException("Create bucket failed: " + e.getMessage(), e);
        }
    }

    public Boolean deleteBucket(String bucket) {
        try {
            DeleteBucketRequest request = DeleteBucketRequest.builder().bucket(bucket).build();
            s3Client.deleteBucket(request);
            log.info("Bucket deleted: {}", bucket);
            return true;
        } catch (AwsServiceException e) {
            log.error("Delete bucket failed: bucket={}, code={}, msg={}", bucket, e.statusCode(), e.getMessage());
            throw new RuntimeException("Delete bucket failed: " + e.getMessage(), e);
        }
    }

    public List<String> listBuckets() {
        try {
            ListBucketsResponse resp = s3Client.listBuckets();
            return resp.buckets().stream().map(Bucket::name).collect(Collectors.toList());
        } catch (AwsServiceException e) {
            log.error("List buckets failed: code={}, msg={}", e.statusCode(), e.getMessage());
            throw new RuntimeException("List buckets failed: " + e.getMessage(), e);
        }
    }

    // ========== 简单上传/下载 ==========

    public StorageUploadResult upload(String bucket, String objectKey, InputStream inputStream, Long contentLength, String contentType) {
        if (contentLength == null) {
            throw new IllegalArgumentException("contentLength must not be null");
        }
        try {
            PutObjectRequest.Builder reqBuilder = PutObjectRequest.builder()
                    .bucket(bucket)
                    .key(objectKey);
            if (contentType != null) {
                reqBuilder.contentType(contentType);
            }
            PutObjectResponse resp = s3Client.putObject(reqBuilder.build(),
                    RequestBody.fromInputStream(inputStream, contentLength));
            return StorageUploadResult.builder()
                    .bucket(bucket)
                    .objectKey(objectKey)
                    .eTag(resp.eTag())
                    .size(contentLength)
                    .contentType(contentType)
                    .fileUrl(buildFileUrl(bucket, objectKey))
                    .multipart(false)
                    .build();
        } catch (AwsServiceException e) {
            log.error("Upload failed: bucket={}, key={}, code={}, msg={}", bucket, objectKey, e.statusCode(), e.getMessage());
            throw new RuntimeException("Upload failed: " + e.getMessage(), e);
        }
    }

    public StorageUploadResult upload(String bucket, String objectKey, byte[] content, String contentType) {
        return upload(bucket, objectKey, new ByteArrayInputStream(content), (long) content.length, contentType);
    }

    public StorageDownloadResult download(String bucket, String objectKey) {
        try {
            GetObjectRequest request = GetObjectRequest.builder()
                    .bucket(bucket)
                    .key(objectKey)
                    .build();
            ResponseInputStream<GetObjectResponse> resp = s3Client.getObject(request);
            return StorageDownloadResult.builder()
                    .bucket(bucket)
                    .objectKey(objectKey)
                    .inputStream(resp)
                    .contentLength(resp.response().contentLength())
                    .contentType(resp.response().contentType())
                    .eTag(resp.response().eTag())
                    .build();
        } catch (NoSuchKeyException e) {
            log.warn("Download object not found: bucket={}, key={}", bucket, objectKey);
            return null;
        } catch (AwsServiceException e) {
            log.error("Download failed: bucket={}, key={}, code={}, msg={}", bucket, objectKey, e.statusCode(), e.getMessage());
            throw new RuntimeException("Download failed: " + e.getMessage(), e);
        }
    }

    public StorageDownloadResult downloadRange(String bucket, String objectKey, Long rangeStart, Long rangeEnd) {
        if (rangeStart == null) {
            throw new IllegalArgumentException("rangeStart must not be null");
        }
        try {
            String range = "bytes=" + rangeStart + "-" + (rangeEnd != null ? String.valueOf(rangeEnd) : "");
            GetObjectRequest request = GetObjectRequest.builder()
                    .bucket(bucket)
                    .key(objectKey)
                    .range(range)
                    .build();
            ResponseInputStream<GetObjectResponse> resp = s3Client.getObject(request);
            return StorageDownloadResult.builder()
                    .bucket(bucket)
                    .objectKey(objectKey)
                    .inputStream(resp)
                    .contentLength(resp.response().contentLength())
                    .contentType(resp.response().contentType())
                    .eTag(resp.response().eTag())
                    .rangeStart(rangeStart)
                    .rangeEnd(rangeEnd)
                    .build();
        } catch (NoSuchKeyException e) {
            log.warn("Download range object not found: bucket={}, key={}", bucket, objectKey);
            return null;
        } catch (AwsServiceException e) {
            log.error("Download range failed: bucket={}, key={}, code={}, msg={}", bucket, objectKey, e.statusCode(), e.getMessage());
            throw new RuntimeException("Download range failed: " + e.getMessage(), e);
        }
    }

    public Boolean deleteObject(String bucket, String objectKey) {
        try {
            DeleteObjectRequest request = DeleteObjectRequest.builder()
                    .bucket(bucket)
                    .key(objectKey)
                    .build();
            s3Client.deleteObject(request);
            return true;
        } catch (AwsServiceException e) {
            log.error("Delete object failed: bucket={}, key={}, code={}, msg={}", bucket, objectKey, e.statusCode(), e.getMessage());
            throw new RuntimeException("Delete object failed: " + e.getMessage(), e);
        }
    }

    public Boolean objectExists(String bucket, String objectKey) {
        try {
            HeadObjectRequest request = HeadObjectRequest.builder()
                    .bucket(bucket)
                    .key(objectKey)
                    .build();
            s3Client.headObject(request);
            return true;
        } catch (NoSuchKeyException e) {
            return false;
        } catch (AwsServiceException e) {
            if (e.statusCode() == 404) {
                return false;
            }
            log.warn("Check object exists failed: bucket={}, key={}, code={}, msg={}", bucket, objectKey, e.statusCode(), e.getMessage());
            throw e;
        }
    }

    // ========== 分片上传 ==========

    public MultipartInitResult initMultipartUpload(String bucket, String objectKey, String contentType) {
        try {
            CreateMultipartUploadRequest.Builder reqBuilder = CreateMultipartUploadRequest.builder()
                    .bucket(bucket)
                    .key(objectKey);
            if (contentType != null) {
                reqBuilder.contentType(contentType);
            }
            CreateMultipartUploadResponse resp = s3Client.createMultipartUpload(reqBuilder.build());
            log.debug("Multipart upload inited: bucket={}, key={}, uploadId={}", bucket, objectKey, resp.uploadId());
            return MultipartInitResult.builder()
                    .bucket(bucket)
                    .objectKey(objectKey)
                    .uploadId(resp.uploadId())
                    .build();
        } catch (AwsServiceException e) {
            log.error("Init multipart upload failed: bucket={}, key={}, code={}, msg={}", bucket, objectKey, e.statusCode(), e.getMessage());
            throw new RuntimeException("Init multipart upload failed: " + e.getMessage(), e);
        }
    }

    public MultipartPartResult uploadPart(String bucket, String objectKey, String uploadId, Integer partNumber,
                                        InputStream inputStream, Long partSize) {
        try {
            UploadPartRequest request = UploadPartRequest.builder()
                    .bucket(bucket)
                    .key(objectKey)
                    .uploadId(uploadId)
                    .partNumber(partNumber)
                    .build();
            UploadPartResponse resp = s3Client.uploadPart(request, RequestBody.fromInputStream(inputStream, partSize));
            return MultipartPartResult.builder()
                    .partNumber(partNumber)
                    .eTag(resp.eTag())
                    .partSize(partSize)
                    .build();
        } catch (AwsServiceException e) {
            log.error("Upload part failed: bucket={}, key={}, part={}, uploadId={}, code={}, msg={}",
                    bucket, objectKey, partNumber, uploadId, e.statusCode(), e.getMessage());
            throw new RuntimeException("Upload part failed: " + e.getMessage(), e);
        }
    }

    public StorageUploadResult completeMultipartUpload(String bucket, String objectKey, String uploadId,
                                                       List<MultipartPartResult> parts) {
        try {
            List<CompletedPart> completedParts = parts.stream()
                    .sorted((a, b) -> a.getPartNumber().compareTo(b.getPartNumber()))
                    .map(p -> CompletedPart.builder()
                            .partNumber(p.getPartNumber())
                            .eTag(p.getETag())
                            .build())
                    .collect(Collectors.toList());

            CompleteMultipartUploadRequest request = CompleteMultipartUploadRequest.builder()
                    .bucket(bucket)
                    .key(objectKey)
                    .uploadId(uploadId)
                    .multipartUpload(CompletedMultipartUpload.builder().parts(completedParts).build())
                    .build();

            CompleteMultipartUploadResponse resp = s3Client.completeMultipartUpload(request);
            log.info("Multipart upload completed: bucket={}, key={}, parts={}", bucket, objectKey, parts.size());
            return StorageUploadResult.builder()
                    .bucket(bucket)
                    .objectKey(objectKey)
                    .eTag(resp.eTag())
                    .fileUrl(buildFileUrl(bucket, objectKey))
                    .multipart(true)
                    .partCount(parts.size())
                    .build();
        } catch (AwsServiceException e) {
            log.error("Complete multipart upload failed: bucket={}, key={}, uploadId={}, code={}, msg={}",
                    bucket, objectKey, uploadId, e.statusCode(), e.getMessage());
            throw new RuntimeException("Complete multipart upload failed: " + e.getMessage(), e);
        }
    }

    public Boolean abortMultipartUpload(String bucket, String objectKey, String uploadId) {
        try {
            AbortMultipartUploadRequest request = AbortMultipartUploadRequest.builder()
                    .bucket(bucket)
                    .key(objectKey)
                    .uploadId(uploadId)
                    .build();
            s3Client.abortMultipartUpload(request);
            log.info("Multipart upload aborted: bucket={}, key={}, uploadId={}", bucket, objectKey, uploadId);
            return true;
        } catch (AwsServiceException e) {
            log.error("Abort multipart upload failed: bucket={}, key={}, uploadId={}, code={}, msg={}",
                    bucket, objectKey, uploadId, e.statusCode(), e.getMessage());
            throw new RuntimeException("Abort multipart upload failed: " + e.getMessage(), e);
        }
    }

    public List<Integer> listUploadedParts(String bucket, String objectKey, String uploadId) {
        try {
            List<Integer> result = new ArrayList<>();
            ListPartsResponse resp;
            Integer partNumberMarker = null;
            do {
                ListPartsRequest.Builder reqBuilder = ListPartsRequest.builder()
                        .bucket(bucket)
                        .key(objectKey)
                        .uploadId(uploadId);
                if (partNumberMarker != null) {
                    reqBuilder.partNumberMarker(partNumberMarker);
                }
                resp = s3Client.listParts(reqBuilder.build());
                for (Part part : resp.parts()) {
                    result.add(part.partNumber());
                }
                partNumberMarker = resp.nextPartNumberMarker();
            } while (Boolean.TRUE.equals(resp.isTruncated()));
            return result;
        } catch (AwsServiceException e) {
            log.error("List uploaded parts failed: bucket={}, key={}, uploadId={}, code={}, msg={}",
                    bucket, objectKey, uploadId, e.statusCode(), e.getMessage());
            throw new RuntimeException("List uploaded parts failed: " + e.getMessage(), e);
        }
    }

    // ========== 预签名 URL ==========

    public String generatePresignedUploadUrl(String bucket, String objectKey, Long expireSeconds) {
        if (expireSeconds == null || expireSeconds <= 0) {
            throw new IllegalArgumentException("expireSeconds must be positive");
        }
        try {
            PutObjectRequest objectRequest = PutObjectRequest.builder()
                    .bucket(bucket)
                    .key(objectKey)
                    .build();
            PutObjectPresignRequest presignRequest = PutObjectPresignRequest.builder()
                    .signatureDuration(Duration.ofSeconds(expireSeconds))
                    .putObjectRequest(objectRequest)
                    .build();
            return s3Presigner.presignPutObject(presignRequest).url().toString();
        } catch (Exception e) {
            log.error("Generate presigned upload url failed: bucket={}, key={}, msg={}", bucket, objectKey, e.getMessage());
            throw new RuntimeException("Generate presigned upload url failed: " + e.getMessage(), e);
        }
    }

    public String generatePresignedDownloadUrl(String bucket, String objectKey, Long expireSeconds) {
        if (expireSeconds == null || expireSeconds <= 0) {
            throw new IllegalArgumentException("expireSeconds must be positive");
        }
        try {
            GetObjectRequest objectRequest = GetObjectRequest.builder()
                    .bucket(bucket)
                    .key(objectKey)
                    .build();
            GetObjectPresignRequest presignRequest = GetObjectPresignRequest.builder()
                    .signatureDuration(Duration.ofSeconds(expireSeconds))
                    .getObjectRequest(objectRequest)
                    .build();
            return s3Presigner.presignGetObject(presignRequest).url().toString();
        } catch (Exception e) {
            log.error("Generate presigned download url failed: bucket={}, key={}, msg={}", bucket, objectKey, e.getMessage());
            throw new RuntimeException("Generate presigned download url failed: " + e.getMessage(), e);
        }
    }
}
