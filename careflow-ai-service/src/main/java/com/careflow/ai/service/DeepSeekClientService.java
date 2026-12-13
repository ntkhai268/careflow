package com.careflow.ai.service;

import com.careflow.ai.dto.response.VoiceExtractedFields;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;

import java.time.Duration;
import java.util.List;
import java.util.Map;

@Service
@Slf4j
public class DeepSeekClientService {

    @Value("${deepseek.api-key:}")
    private String apiKey;

    @Value("${deepseek.model:deepseek-chat}")
    private String model;

    @Value("${deepseek.timeout-seconds:30}")
    private long timeoutSeconds = 30;

    private final WebClient webClient;
    private final ObjectMapper objectMapper;

    public DeepSeekClientService(WebClient.Builder webClientBuilder, ObjectMapper objectMapper) {
        this.webClient = webClientBuilder.baseUrl("https://api.deepseek.com").build();
        this.objectMapper = objectMapper;
    }

    public boolean isDeepSeekConfigured() {
        return apiKey != null && !apiKey.trim().isEmpty();
    }

    public String generateClinicalContent(String systemInstructionText, String userPromptText) {
        if (!isDeepSeekConfigured()) {
            log.warn("DeepSeek API key is not configured.");
            return null;
        }

        try {
            Map<String, Object> requestPayload = Map.of(
                    "model", model,
                    "messages", List.of(
                            Map.of("role", "system", "content", systemInstructionText),
                            Map.of("role", "user", "content", userPromptText)
                    ),
                    "stream", false
            );

            String responseBody = webClient.post()
                    .uri("/chat/completions")
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + apiKey)
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue(requestPayload)
                    .retrieve()
                    .bodyToMono(String.class)
                    .timeout(Duration.ofSeconds(Math.max(5, timeoutSeconds)))
                    .block();

            if (responseBody != null) {
                JsonNode root = objectMapper.readTree(responseBody);
                JsonNode contentNode = root.path("choices").get(0).path("message").path("content");
                if (!contentNode.isMissingNode()) {
                    log.info("Successfully generated clinical content using DeepSeek model: {}", model);
                    return contentNode.asText();
                }
            }
        } catch (Exception e) {
            log.error("Failed to call DeepSeek API: {}", e.getMessage());
        }

        return null;
    }

    public VoiceExtractedFields extractClinicalFieldsFromTranscript(String transcriptText) {
        if (!isDeepSeekConfigured() || transcriptText == null || transcriptText.trim().isEmpty()) {
            return null;
        }

        String systemInstruction = """
                Bạn là một trợ lý y tế AI chuyên nghiệp cho hệ thống bệnh viện CareFlow.
                Hãy phân tích đoạn lời nói/văn bản khám bệnh của bác sĩ và trích xuất thông tin thành JSON hợp lệ có cấu trúc chính xác như sau:
                {
                  "heartRate": "số nhịp tim/mạch ví dụ '80' (chỉ chuỗi số), null nếu không nhắc tới",
                  "bloodPressure": "huyết áp ví dụ '120/80', null nếu không nhắc tới",
                  "temperature": "thân nhiệt độ C ví dụ '37.5', null nếu không nhắc tới",
                  "spo2": "chỉ số SpO2 % ví dụ '98', null nếu không nhắc tới",
                  "height": "chiều cao cm ví dụ '170', null nếu không nhắc tới",
                  "weight": "cân nặng kg ví dụ '65', null nếu không nhắc tới",
                  "symptoms": "triệu chứng bệnh nhân mô tả, null nếu không nhắc tới",
                  "clinicalNotes": "diễn biến lâm sàng/kết quả khám thể chất, null nếu không nhắc tới",
                  "icd10Code": "mã bệnh ICD-10 tương ứng ví dụ 'J20.9' hoặc 'J00', null nếu không rõ",
                  "icd10Name": "tên chuẩn y khoa theo ICD-10, null nếu không rõ",
                  "diagnosis": "chẩn đoán bệnh của bác sĩ, null nếu không nhắc tới"
                }
                Quy tắc bắt buộc:
                1. Trả về đúng 1 JSON Object duy nhất.
                2. KHÔNG thêm bất kỳ văn bản giải thích hay code block markdown nào khác.
                """;

        String userPrompt = "Đoạn lời nói của bác sĩ: " + transcriptText;
        String rawResponse = generateClinicalContent(systemInstruction, userPrompt);
        if (rawResponse == null) {
            return null;
        }

        try {
            String jsonString = rawResponse.trim();
            if (jsonString.startsWith("```json")) {
                jsonString = jsonString.substring(7);
            }
            if (jsonString.startsWith("```")) {
                jsonString = jsonString.substring(3);
            }
            if (jsonString.endsWith("```")) {
                jsonString = jsonString.substring(0, jsonString.length() - 3);
            }
            jsonString = jsonString.trim();

            VoiceExtractedFields fields = objectMapper.readValue(jsonString, VoiceExtractedFields.class);
            log.info("DeepSeek successfully extracted clinical fields using model {}", model);
            return fields;
        } catch (Exception e) {
            log.warn("DeepSeek failed to parse clinical fields JSON: {}", e.getMessage());
            return null;
        }
    }
}
