package com.back.spi.storage.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class MultipartPartResult {

    private Integer partNumber;

    private String eTag;

    private Long partSize;
}
