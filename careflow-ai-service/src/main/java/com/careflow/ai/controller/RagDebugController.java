package com.careflow.ai.controller;

import com.careflow.ai.dto.rag.RagDebugRequest;
import com.careflow.ai.dto.rag.RagDebugResponse;
import com.careflow.ai.service.AiClinicalAssistantService;
import com.careflow.common.dto.ApiResponse;
import org.springframework.context.annotation.Profile;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Internal diagnostic & ablation endpoint for CareFlow Clinical RAG v2.
 * Enabled strictly in local/dev/eval profiles.
 */
@RestController
@RequestMapping("/api/ai/internal")
@Profile({"local", "dev", "eval"})
public class RagDebugController {

    private final AiClinicalAssistantService assistantService;

    public RagDebugController(AiClinicalAssistantService assistantService) {
        this.assistantService = assistantService;
    }

    @PostMapping("/rag-debug")
    public ResponseEntity<ApiResponse<RagDebugResponse>> debugRag(@RequestBody RagDebugRequest request) {
        RagDebugResponse response = assistantService.executeRagDebug(request != null ? request : new RagDebugRequest());
        return ResponseEntity.ok()
                .cacheControl(CacheControl.noStore())
                .body(ApiResponse.success(response));
    }
}
