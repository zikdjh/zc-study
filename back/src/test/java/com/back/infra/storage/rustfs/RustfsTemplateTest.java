package com.back.infra.storage.rustfs;

import com.back.config.properties.StorageProperties;
import com.back.spi.storage.dto.*;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.MockedStatic;
import org.mockito.junit.jupiter.MockitoExtension;
import software.amazon.awssdk.awscore.exception.AwsErrorDetails;
import software.amazon.awssdk.core.ResponseInputStream;
import software.amazon.awssdk.core.sync.RequestBody;
import software.amazon.awssdk.http.SdkHttpResponse;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.model.*;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;
import software.amazon.awssdk.services.s3.presigner.model.GetObjectPresignRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedGetObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedPutObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PutObjectPresignRequest;

import java.io.ByteArrayInputStream;
import java.io.InputStream;
import java.net.URI;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.*;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class RustfsTemplateTest {

    @Mock
    private S3Client s3Client;

    @Mock
    private S3Presigner s3Presigner;

    private StorageProperties storageProperties;

    private RustfsTemplate rustfsTemplate;

    @BeforeEach
    void setUp() {
        storageProperties = new StorageProperties();
        storageProperties.setType("rustfs");
        StorageProperties.Rustfs rustfs = new StorageProperties.Rustfs();
        rustfs.setEndpoint("http://localhost:19000");
        rustfs.setAccessKey("test-ak");
        rustfs.setSecretKey("test-sk");
        rustfs.setRegion("us-east-1");
        rustfs.setPathStyleAccess(true);
        Map<String, String> buckets = new HashMap<>();
        buckets.put("resource-doc", "resource-doc");
        rustfs.setBuckets(buckets);
        storageProperties.setRustfs(rustfs);

        rustfsTemplate = new RustfsTemplate(s3Client, s3Presigner, storageProperties);
    }

    @AfterEach
    void tearDown() {
        rustfsTemplate.close();
    }

    // ========== 存储桶测试 ==========

    @Test
    void bucketExists_ShouldReturnTrue_WhenBucketExists() {
        when(s3Client.headBucket(any(HeadBucketRequest.class))).thenReturn(HeadBucketResponse.builder().build());
        assertTrue(rustfsTemplate.bucketExists("test-bucket"));
    }

    @Test
    void bucketExists_ShouldReturnFalse_WhenNoSuchBucket() {
        when(s3Client.headBucket(any(HeadBucketRequest.class)))
                .thenThrow(NoSuchBucketException.builder().message("not found").build());
        assertFalse(rustfsTemplate.bucketExists("missing-bucket"));
    }

    @Test
    void createBucket_ShouldReturnTrue_WhenNewBucket() {
        when(s3Client.headBucket(any(HeadBucketRequest.class)))
                .thenThrow(NoSuchBucketException.builder().message("not found").build());
        when(s3Client.createBucket(any(CreateBucketRequest.class)))
                .thenReturn(CreateBucketResponse.builder().build());
        assertTrue(rustfsTemplate.createBucket("new-bucket"));
        verify(s3Client).createBucket(any(CreateBucketRequest.class));
    }

    @Test
    void createBucket_ShouldReturnTrue_WhenBucketAlreadyOwned() {
        when(s3Client.headBucket(any(HeadBucketRequest.class)))
                .thenThrow(NoSuchBucketException.builder().message("not found").build());
        when(s3Client.createBucket(any(CreateBucketRequest.class)))
                .thenThrow(BucketAlreadyOwnedByYouException.builder().message("owned").build());
        assertTrue(rustfsTemplate.createBucket("existing-bucket"));
    }

    @Test
    void deleteBucket_ShouldReturnTrue() {
        when(s3Client.deleteBucket(any(DeleteBucketRequest.class)))
                .thenReturn(DeleteBucketResponse.builder().build());
        assertTrue(rustfsTemplate.deleteBucket("test-bucket"));
    }

    @Test
    void listBuckets_ShouldReturnNames() {
        List<Bucket> buckets = Arrays.asList(
                Bucket.builder().name("b1").build(),
                Bucket.builder().name("b2").build()
        );
        when(s3Client.listBuckets()).thenReturn(ListBucketsResponse.builder().buckets(buckets).build());
        List<String> result = rustfsTemplate.listBuckets();
        assertEquals(2, result.size());
        assertTrue(result.contains("b1"));
        assertTrue(result.contains("b2"));
    }

    // ========== 简单上传/下载测试 ==========

    @Test
    void uploadBytes_ShouldReturnResult() {
        byte[] content = "hello world".getBytes(StandardCharsets.UTF_8);
        PutObjectResponse resp = PutObjectResponse.builder().eTag("\"abc123\"").build();
        when(s3Client.putObject(any(PutObjectRequest.class), any(RequestBody.class))).thenReturn(resp);

        StorageUploadResult result = rustfsTemplate.upload("bucket", "key.txt", content, "text/plain");
        assertEquals("bucket", result.getBucket());
        assertEquals("key.txt", result.getObjectKey());
        assertEquals("\"abc123\"", result.getETag());
        assertEquals(content.length, result.getSize());
        assertEquals("text/plain", result.getContentType());
        assertFalse(result.getMultipart());
    }

    @Test
    void uploadStream_ShouldReturnResult() {
        byte[] content = "stream data".getBytes(StandardCharsets.UTF_8);
        InputStream is = new ByteArrayInputStream(content);
        PutObjectResponse resp = PutObjectResponse.builder().eTag("\"etag\"").build();
        when(s3Client.putObject(any(PutObjectRequest.class), any(RequestBody.class))).thenReturn(resp);

        StorageUploadResult result = rustfsTemplate.upload("b", "k", is, (long) content.length, "application/octet-stream");
        assertEquals((long) content.length, result.getSize());
    }

    @Test
    void download_ShouldReturnResult() {
        byte[] data = "downloaded".getBytes(StandardCharsets.UTF_8);
        GetObjectResponse responseMeta = GetObjectResponse.builder()
                .contentLength((long) data.length)
                .contentType("text/plain")
                .eTag("\"d1\"")
                .build();
        ResponseInputStream<GetObjectResponse> ris = new ResponseInputStream<>(
                responseMeta, new ByteArrayInputStream(data));
        when(s3Client.getObject(any(GetObjectRequest.class))).thenReturn(ris);

        StorageDownloadResult result = rustfsTemplate.download("b", "dl.txt");
        assertNotNull(result);
        assertEquals("b", result.getBucket());
        assertEquals("dl.txt", result.getObjectKey());
        assertEquals((long) data.length, result.getContentLength());
    }

    @Test
    void download_ShouldReturnNull_WhenNoSuchKey() {
        when(s3Client.getObject(any(GetObjectRequest.class)))
                .thenThrow(NoSuchKeyException.builder().message("no key").build());
        assertNull(rustfsTemplate.download("b", "missing.txt"));
    }

    @Test
    void downloadRange_ShouldSetRangeFields() {
        byte[] data = "range-data".getBytes(StandardCharsets.UTF_8);
        GetObjectResponse responseMeta = GetObjectResponse.builder()
                .contentLength((long) data.length)
                .contentType("text/plain")
                .eTag("\"r1\"")
                .build();
        ResponseInputStream<GetObjectResponse> ris = new ResponseInputStream<>(
                responseMeta, new ByteArrayInputStream(data));
        when(s3Client.getObject(any(GetObjectRequest.class))).thenReturn(ris);

        StorageDownloadResult result = rustfsTemplate.downloadRange("b", "r.txt", 0L, 100L);
        assertNotNull(result);
        assertEquals(0L, result.getRangeStart());
        assertEquals(100L, result.getRangeEnd());
    }

    @Test
    void deleteObject_ShouldReturnTrue() {
        when(s3Client.deleteObject(any(DeleteObjectRequest.class)))
                .thenReturn(DeleteObjectResponse.builder().build());
        assertTrue(rustfsTemplate.deleteObject("b", "k"));
    }

    @Test
    void objectExists_ShouldReturnTrue_WhenExists() {
        when(s3Client.headObject(any(HeadObjectRequest.class))).thenReturn(HeadObjectResponse.builder().build());
        assertTrue(rustfsTemplate.objectExists("b", "k"));
    }

    @Test
    void objectExists_ShouldReturnFalse_WhenNoSuchKey() {
        when(s3Client.headObject(any(HeadObjectRequest.class)))
                .thenThrow(NoSuchKeyException.builder().message("no key").build());
        assertFalse(rustfsTemplate.objectExists("b", "k"));
    }

    // ========== 分片上传测试 ==========

    @Test
    void initMultipartUpload_ShouldReturnUploadId() {
        CreateMultipartUploadResponse resp = CreateMultipartUploadResponse.builder()
                .bucket("b")
                .key("k")
                .uploadId("upload-123")
                .build();
        when(s3Client.createMultipartUpload(any(CreateMultipartUploadRequest.class))).thenReturn(resp);

        MultipartInitResult result = rustfsTemplate.initMultipartUpload("b", "k", "text/plain");
        assertEquals("upload-123", result.getUploadId());
        assertEquals("b", result.getBucket());
        assertEquals("k", result.getObjectKey());
    }

    @Test
    void uploadPart_ShouldReturnPartResult() {
        byte[] partData = "part-1-data".getBytes(StandardCharsets.UTF_8);
        UploadPartResponse resp = UploadPartResponse.builder().eTag("\"p1\"").build();
        when(s3Client.uploadPart(any(UploadPartRequest.class), any(RequestBody.class))).thenReturn(resp);

        MultipartPartResult result = rustfsTemplate.uploadPart("b", "k", "u1", 1,
                new ByteArrayInputStream(partData), (long) partData.length);
        assertEquals(1, result.getPartNumber());
        assertEquals("\"p1\"", result.getETag());
        assertEquals((long) partData.length, result.getPartSize());
    }

    @Test
    void completeMultipartUpload_ShouldReturnFinalResult() {
        List<MultipartPartResult> parts = Arrays.asList(
                MultipartPartResult.builder().partNumber(1).eTag("\"p1\"").build(),
                MultipartPartResult.builder().partNumber(2).eTag("\"p2\"").build()
        );
        CompleteMultipartUploadResponse resp = CompleteMultipartUploadResponse.builder()
                .bucket("b")
                .key("k")
                .eTag("\"final-etag\"")
                .build();
        when(s3Client.completeMultipartUpload(any(CompleteMultipartUploadRequest.class))).thenReturn(resp);

        StorageUploadResult result = rustfsTemplate.completeMultipartUpload("b", "k", "u1", parts);
        assertTrue(result.getMultipart());
        assertEquals(2, result.getPartCount());
        assertEquals("\"final-etag\"", result.getETag());
    }

    @Test
    void abortMultipartUpload_ShouldReturnTrue() {
        when(s3Client.abortMultipartUpload(any(AbortMultipartUploadRequest.class)))
                .thenReturn(AbortMultipartUploadResponse.builder().build());
        assertTrue(rustfsTemplate.abortMultipartUpload("b", "k", "u1"));
    }

    @Test
    void listUploadedParts_ShouldReturnPartNumbers() {
        ListPartsResponse resp = ListPartsResponse.builder()
                .parts(Arrays.asList(
                        Part.builder().partNumber(1).build(),
                        Part.builder().partNumber(2).build()
                ))
                .isTruncated(false)
                .build();
        when(s3Client.listParts(any(ListPartsRequest.class))).thenReturn(resp);

        List<Integer> result = rustfsTemplate.listUploadedParts("b", "k", "u1");
        assertEquals(2, result.size());
        assertTrue(result.contains(1));
        assertTrue(result.contains(2));
    }

    @Test
    void listUploadedParts_ShouldHandlePagination() {
        ListPartsResponse resp1 = ListPartsResponse.builder()
                .parts(Collections.singletonList(Part.builder().partNumber(1).build()))
                .isTruncated(true)
                .nextPartNumberMarker(1)
                .build();
        ListPartsResponse resp2 = ListPartsResponse.builder()
                .parts(Collections.singletonList(Part.builder().partNumber(2).build()))
                .isTruncated(false)
                .build();
        when(s3Client.listParts(any(ListPartsRequest.class))).thenReturn(resp1, resp2);

        List<Integer> result = rustfsTemplate.listUploadedParts("b", "k", "u1");
        assertEquals(2, result.size());
    }

    // ========== 预签名 URL 测试 ==========

    @Test
    void generatePresignedUploadUrl_ShouldReturnUrlString() throws Exception {
        PresignedPutObjectRequest presigned = mock(PresignedPutObjectRequest.class);
        when(presigned.url()).thenReturn(new URL("http://localhost:19000/b/k?X-Amz-Signature=abc"));
        when(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class))).thenReturn(presigned);

        String url = rustfsTemplate.generatePresignedUploadUrl("b", "k", 3600L);
        assertNotNull(url);
        assertTrue(url.contains("localhost:19000"));
    }

    @Test
    void generatePresignedDownloadUrl_ShouldReturnUrlString() throws Exception {
        PresignedGetObjectRequest presigned = mock(PresignedGetObjectRequest.class);
        when(presigned.url()).thenReturn(new URL("http://localhost:19000/b/k?token=xyz"));
        when(s3Presigner.presignGetObject(any(GetObjectPresignRequest.class))).thenReturn(presigned);

        String url = rustfsTemplate.generatePresignedDownloadUrl("b", "k", 1800L);
        assertNotNull(url);
        assertTrue(url.contains("token=xyz"));
    }

    // ========== fileUrl 构建测试 ==========

    @Test
    void uploadResult_ShouldContainPathStyleFileUrl() {
        byte[] content = "t".getBytes(StandardCharsets.UTF_8);
        when(s3Client.putObject(any(PutObjectRequest.class), any(RequestBody.class)))
                .thenReturn(PutObjectResponse.builder().eTag("\"e\"").build());
        StorageUploadResult result = rustfsTemplate.upload("mybucket", "dir/file.txt", content, "text/plain");
        // path-style access: endpoint/bucket/key
        assertEquals("http://localhost:19000/mybucket/dir/file.txt", result.getFileUrl());
    }
}
