package com.back.shared.web;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

class ApiResponseTest {

    @Test
    void success_response_contains_payload() {
        ApiResponse<String> response = ApiResponse.success("payload");

        assertEquals(ApiResponse.SUCCESS, response.getCode());
        assertEquals("success", response.getMessage());
        assertEquals("payload", response.getData());
    }

    @Test
    void failure_response_contains_code_and_message() {
        ApiResponse<Void> response = ApiResponse.failure(400, "invalid request");

        assertEquals(400, response.getCode());
        assertEquals("invalid request", response.getMessage());
        assertNull(response.getData());
    }
}
