package com.careflow.ai.rag;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Strips or masks patient-identifying PII/PHI before text is included in external LLM prompts.
 */
public final class PhiScrubber {

    private static final ObjectMapper JSON = new ObjectMapper();

    private static final Pattern UUID_PATTERN = Pattern.compile(
            "(?i)\\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\\b");

    private static final Pattern VN_PHONE_PATTERN = Pattern.compile(
            "(?<!\\d)(?:\\+84|84|0)(?:3|5|7|8|9)\\d{8}(?!\\d)|(?<!\\d)0\\d{9,10}(?!\\d)");

    private static final Pattern NATIONAL_ID_PATTERN = Pattern.compile(
            "(?<![\\d.,/\\-])(?:\\d{12}|\\d{9})(?![\\d.,/\\-])");

    private static final Pattern GENDER_PATTERN = Pattern.compile(
            "(?iuU)(?<![\\p{L}\\p{N}])(nam|nữ|nu)(?![\\p{L}\\p{N}])");

    private static final Pattern AGE_PATTERN = Pattern.compile(
            "(?iuU)(?<![\\p{L}\\p{N}])\\d{1,3}\\s*(?:tháng\\s*tuổi|thang\\s*tuoi|tuổi|tuoi|tháng|thang)(?![\\p{L}\\p{N}])");

    private static final Pattern WEIGHT_PATTERN = Pattern.compile(
            "(?iuU)(?<![\\p{L}\\p{N}])\\d{1,3}(?:[.,]\\d+)?\\s*kg(?![\\p{L}\\p{N}])");

    private static final Set<String> IDENTIFYING_JSON_FIELDS = Set.of(
            "fullname", "patientname", "name", "phone", "phonenumber",
            "idcardnumber", "cccd", "cmnd", "insurancenumber", "bhyt",
            "address", "email", "patientid", "consultationid", "owneruserid"
    );

    private PhiScrubber() {
    }

    public static String maskIdentifiers(String text) {
        if (text == null || text.isBlank()) {
            return "";
        }
        String scrubbed = UUID_PATTERN.matcher(text).replaceAll("[ID]");
        scrubbed = VN_PHONE_PATTERN.matcher(scrubbed).replaceAll("[PHONE]");
        scrubbed = NATIONAL_ID_PATTERN.matcher(scrubbed).replaceAll("[ID_NUMBER]");
        return scrubbed;
    }

    public static String scrubPageData(String pageData) {
        if (pageData == null || pageData.isBlank()) {
            return "";
        }
        String trimmed = pageData.trim();
        String prefix = "";
        if (trimmed.startsWith("Dữ liệu ca khám:")) {
            prefix = "Dữ liệu ca khám: ";
            trimmed = trimmed.substring("Dữ liệu ca khám:".length()).trim();
        }

        if (trimmed.startsWith("{") && trimmed.endsWith("}")) {
            String scrubbedJson = scrubJsonPageData(trimmed);
            if (scrubbedJson != null) {
                return prefix + scrubbedJson;
            }
        }

        String[] segments = trimmed.split("\\s*\\|\\s*|\\r?\\n");
        List<String> safeSegments = new ArrayList<>();
        for (String seg : segments) {
            if (seg == null || seg.isBlank()) {
                continue;
            }
            int colonIdx = seg.indexOf(':');
            if (colonIdx <= 0) {
                safeSegments.add(maskIdentifiers(seg.trim()));
                continue;
            }
            String rawLabel = seg.substring(0, colonIdx).trim();
            String labelNorm = VietnameseSparseQueryBuilder.unaccentLower(rawLabel);
            String value = seg.substring(colonIdx + 1).trim();

            if (isDroppedIdentityLabel(labelNorm)) {
                continue;
            }
            if (isPatientDemographicLabel(labelNorm)) {
                String anonymousDemo = extractAnonymousDemographics(value);
                if (!anonymousDemo.isEmpty()) {
                    safeSegments.add(rawLabel + ": " + anonymousDemo);
                }
                continue;
            }
            safeSegments.add(rawLabel + ": " + maskIdentifiers(value));
        }
        return prefix + String.join(" | ", safeSegments);
    }

    private static String scrubJsonPageData(String jsonText) {
        try {
            JsonNode tree = JSON.readTree(jsonText);
            if (!(tree instanceof ObjectNode obj)) {
                return null;
            }
            List<String> keys = new ArrayList<>();
            obj.fieldNames().forEachRemaining(keys::add);
            for (String key : keys) {
                String normKey = VietnameseSparseQueryBuilder.unaccentLower(key).replaceAll("[^a-z0-9]", "");
                if (IDENTIFYING_JSON_FIELDS.contains(normKey)) {
                    obj.remove(key);
                } else if (obj.get(key).isTextual()) {
                    obj.put(key, maskIdentifiers(obj.get(key).asText()));
                }
            }
            return JSON.writeValueAsString(obj);
        } catch (Exception ignored) {
            return null;
        }
    }

    private static boolean isDroppedIdentityLabel(String labelNorm) {
        return labelNorm.equals("ho ten")
                || labelNorm.equals("ho va ten")
                || labelNorm.equals("sdt")
                || labelNorm.equals("so dien thoai")
                || labelNorm.equals("cccd")
                || labelNorm.equals("cmnd")
                || labelNorm.equals("dia chi")
                || labelNorm.equals("bhyt")
                || labelNorm.equals("so bhyt")
                || labelNorm.equals("ma bn")
                || labelNorm.equals("ma benh nhan")
                || labelNorm.equals("email")
                || labelNorm.equals("consultationid")
                || labelNorm.equals("ma ca kham");
    }

    private static boolean isPatientDemographicLabel(String labelNorm) {
        return labelNorm.startsWith("benh nhan")
                || labelNorm.equals("patient")
                || labelNorm.startsWith("benh nhi");
    }

    private static String extractAnonymousDemographics(String value) {
        if (value == null || value.isBlank()) {
            return "";
        }
        List<String> parts = new ArrayList<>();
        Matcher genderMatcher = GENDER_PATTERN.matcher(value);
        if (genderMatcher.find()) {
            parts.add(genderMatcher.group(1));
        }
        Matcher ageMatcher = AGE_PATTERN.matcher(value);
        if (ageMatcher.find()) {
            parts.add(ageMatcher.group().trim());
        }
        Matcher weightMatcher = WEIGHT_PATTERN.matcher(value);
        if (weightMatcher.find()) {
            parts.add(weightMatcher.group().trim());
        }
        return String.join(", ", parts);
    }
}
