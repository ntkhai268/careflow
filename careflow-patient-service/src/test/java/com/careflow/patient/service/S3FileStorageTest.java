package com.careflow.patient.service;

import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.util.ReflectionTestUtils;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.model.PutObjectRequest;
import software.amazon.awssdk.core.sync.RequestBody;
import static org.mockito.Mockito.*;
import static org.assertj.core.api.Assertions.*;

class S3FileStorageTest {
    @Test void validatesAndScansBeforeSendingToPrivateBucket() {
        FileStorageService storage = new FileStorageService();
        S3Client s3 = mock(S3Client.class);
        UploadScanner scanner = mock(UploadScanner.class);
        ReflectionTestUtils.setField(storage, "s3", s3);
        ReflectionTestUtils.setField(storage, "bucket", "private-bucket");
        ReflectionTestUtils.setField(storage, "scanner", scanner);
        assertThatThrownBy(() -> storage.store(new MockMultipartFile("file", "bad.pdf", "application/pdf", "invalid".getBytes()))).isInstanceOf(RuntimeException.class);
        verifyNoInteractions(s3);
        String key = storage.store(new MockMultipartFile("file", "safe.pdf", "application/pdf", "%PDF-demo".getBytes()));
        assertThat(key).matches("[a-f0-9-]{36}\\.pdf");
        verify(scanner).scan(any());
        verify(s3).putObject(argThat((PutObjectRequest request) -> request.bucket().equals("private-bucket") && request.key().equals(key)), any(RequestBody.class));
    }
}
