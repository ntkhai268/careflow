package com.careflow.ai.rag;

import com.careflow.ai.service.ClinicalHybridSearchService.RankedChunk;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Verifies inline bracket citations ([1], [2], [1, 3]) emitted by the LLM
 * and filters output citations/evidenceRefs to only sources actually referenced.
 */
@Component
public class CitationVerifier {

    private static final Pattern BRACKET_CITATION_PATTERN = Pattern.compile("\\[(\\d+(?:\\s*[,;]\\s*\\d+)*)]");

    public record VerificationResult(
            List<Integer> citedIndices,
            List<Integer> invalidIndices,
            List<RankedChunk> verifiedChunks
    ) {
    }

    public VerificationResult verify(String answerText, List<RankedChunk> promptChunks) {
        if (answerText == null || answerText.isBlank() || promptChunks == null || promptChunks.isEmpty()) {
            return new VerificationResult(List.of(), List.of(), List.of());
        }

        LinkedHashSet<Integer> valid = new LinkedHashSet<>();
        LinkedHashSet<Integer> invalid = new LinkedHashSet<>();

        Matcher matcher = BRACKET_CITATION_PATTERN.matcher(answerText);
        while (matcher.find()) {
            String inner = matcher.group(1);
            for (String token : inner.split("[,;]")) {
                String trimmed = token.trim();
                if (trimmed.isEmpty()) {
                    continue;
                }
                try {
                    int idx = Integer.parseInt(trimmed);
                    if (idx >= 1 && idx <= promptChunks.size()) {
                        valid.add(idx);
                    } else {
                        invalid.add(idx);
                    }
                } catch (NumberFormatException ignored) {
                }
            }
        }

        List<RankedChunk> verified = new ArrayList<>(valid.size());
        for (Integer idx : valid) {
            verified.add(promptChunks.get(idx - 1));
        }

        return new VerificationResult(List.copyOf(valid), List.copyOf(invalid), List.copyOf(verified));
    }
}
