package com.careflow.ai.controller;

import com.careflow.ai.clinical.AiAccess;
import com.careflow.ai.dto.request.ClinicalSuggestionRequest;
import com.careflow.ai.dto.response.ClinicalSuggestionResponse;
import com.careflow.ai.service.AiClinicalAssistantService;
import com.careflow.common.dto.ApiResponse;
import com.careflow.common.exception.BusinessException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/ai")
public class AiClinicalController {
    private static final Logger log = LoggerFactory.getLogger(AiClinicalController.class);

    private final AiClinicalAssistantService service;
    private final AiAccess access;

    public AiClinicalController(AiClinicalAssistantService service, AiAccess access) {
        this.service = service;
        this.access = access;
    }

    public record Question(
            @NotNull UUID consultationId,
            @Size(max = 2000) String question,
            @Size(max = 2000) String message,
            String pageRoute,
            String pageTitle,
            String pageData,
            UUID parentInteractionId) {
    }

    @PostMapping({"/clinical-chat", "/clinical-suggestions"})
    public ResponseEntity<?> ask(@Valid @RequestBody Question q, HttpServletRequest request) {
        var actor = access.doctor(request);

        String prompt = q.message() != null ? q.message()
                : (q.question() != null ? q.question() : "Gợi ý chẩn đoán phân biệt và dữ liệu còn thiếu");

        String pageData = q.pageData();
        try {
            var context = access.context(q.consultationId(), actor);
            if ((pageData == null || pageData.isBlank()) && context != null && context.facts() != null) {
                pageData = "Dữ liệu ca khám: " + context.facts().toString();
            }
        } catch (BusinessException e) {
            // Never swallow authorization, not-found, or invalid consultation state denials.
            if (e.getStatus() < 500) {
                throw e;
            }
            log.warn("Consultation context service unavailable (status={}), falling back to caller pageData for {}",
                    e.getStatus(), q.consultationId());
        }

        ClinicalSuggestionRequest req = ClinicalSuggestionRequest.builder()
                .consultationId(q.consultationId().toString())
                .question(prompt)
                .pageRoute(q.pageRoute())
                .pageTitle(q.pageTitle())
                .pageData(pageData)
                .build();

        ClinicalSuggestionResponse response = service.getClinicalSuggestions(req, actor.id());
        return ResponseEntity.ok()
                .cacheControl(CacheControl.noStore())
                .body(ApiResponse.success(response));
    }

    @GetMapping("/interactions/{id}")
    public ResponseEntity<?> read(@PathVariable UUID id, HttpServletRequest request) {
        var actor = access.doctor(request);
        var res = service.getInteractionById(id.toString(), actor.id());
        if (res != null) {
            return ResponseEntity.ok()
                    .cacheControl(CacheControl.noStore())
                    .body(ApiResponse.success(res));
        }
        var engine = service.engine();
        if (engine == null) {
            throw new BusinessException(404, "Không tìm thấy tương tác trợ lý");
        }
        return ResponseEntity.ok()
                .cacheControl(CacheControl.noStore())
                .body(ApiResponse.success(engine.read(id, request)));
    }

    @GetMapping("/consultations/{id}/interactions")
    public ResponseEntity<?> history(@PathVariable UUID id, HttpServletRequest request) {
        var actor = access.doctor(request);
        var engine = service.engine();
        if (engine == null) {
            try {
                access.context(id, actor);
            } catch (BusinessException e) {
                if (e.getStatus() < 500) {
                    throw e;
                }
            }
            return ResponseEntity.ok()
                    .cacheControl(CacheControl.noStore())
                    .body(ApiResponse.success(List.of()));
        }
        return ResponseEntity.ok()
                .cacheControl(CacheControl.noStore())
                .body(ApiResponse.success(engine.history(id, request)));
    }
}
