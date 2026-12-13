package com.careflow.ai.rag;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Decomposes raw doctor-web pageData (pipe-delimited or JSON) and raw user question
 * into structured clinical slots for clean Track-1 Safety and Track-2 RAG queries.
 */
@Component
public class ClinicalContextDecomposer {

    private static final Pattern ICD10_PATTERN = Pattern.compile("(?<![\\p{L}\\p{N}])([A-Z]\\d{2}(?:\\.\\d{1,2})?)(?![\\p{L}\\p{N}])");
    private static final Pattern PAREN_NOTE_PATTERN = Pattern.compile("\\([^)]*\\)");
    private static final Pattern DOSAGE_UNIT_PATTERN = Pattern.compile(
            "(?iuU)(?<![\\p{L}\\p{N}])\\d+(?:[.,]\\d+)?\\s*(?:mg|g|mcg|ml|l|ui|iu|%|viên|vien|ống|ong|gói|goi|lọ|lo|giọt|giot|nhát|nhat)"
                    + "(?:\\s*/\\s*\\d+(?:[.,]\\d+)?\\s*(?:mg|g|mcg|ml|ngày|ngay|lần|lan|giờ|gio))?(?![\\p{L}\\p{N}])"
    );
    private static final Pattern REGIMEN_WORD_PATTERN = Pattern.compile(
            "(?iuU)(?<![\\p{L}\\p{N}])(?:uống|uong|tiêm|tiem|bôi|boi|nhỏ|nho|xịt|xit|hít|hit|ngậm|ngam|đặt|dat|"
                    + "viên|vien|lần|lan|ngày|ngay|tuần|tuan|sáng|sang|trưa|trua|chiều|chieu|tối|toi|"
                    + "trước|truoc|sau|khi|ăn|an|chia|đều|deu|mỗi|moi)(?![\\p{L}\\p{N}])"
    );
    private static final Pattern MULTISPACE_PATTERN = Pattern.compile("\\s+");
    private static final Pattern ENCOUNTER_REFERENCE_PATTERN = Pattern.compile(
            "(?iuU)(?:\\b(?:benh nhan|nguoi benh|ca|truong hop|tinh trang|trieu chung|ho so|don thuoc)\\s+nay\\b"
                    + "|\\b(?:tiep theo|hien tai|theo ho so|cua benh nhan|cho benh nhan|dang dung|dang su dung)\\b)"
    );
    private static final Pattern SEGMENT_AGE_YEARS_PATTERN = Pattern.compile(
            "(?iuU)(?:^|[\\s,(])(?<![<>]=?\\s*)(\\d{1,3})\\s*(?:tuổi|tuoi)(?![\\p{L}\\p{N}])"
    );
    private static final Pattern SEGMENT_AGE_MONTHS_PATTERN = Pattern.compile(
            "(?iuU)(?:^|[\\s,(])(?<![<>]=?\\s*)(\\d{1,2})\\s*(?:tháng\\s*tuổi|thang\\s*tuoi|tháng|thang)(?![\\p{L}\\p{N}])"
    );
    private static final Pattern QUESTION_AGE_YEARS_PATTERN = Pattern.compile(
            "(?iuU)(?<![\\p{L}\\p{N}])(?:bệnh\\s*nhi|benh\\s*nhi|bệnh\\s*nhân|benh\\s*nhan|bn|trẻ|tre|bé|be|nam|nữ|nu)"
                    + "(?:\\s+(?:nam|nữ|nu))?\\s*,?\\s*(\\d{1,3})\\s*(?:tuổi|tuoi)(?![\\p{L}\\p{N}])"
    );
    private static final Pattern QUESTION_AGE_MONTHS_PATTERN = Pattern.compile(
            "(?iuU)(?<![\\p{L}\\p{N}])(?:bệnh\\s*nhi|benh\\s*nhi|trẻ|tre|bé|be)"
                    + "(?:\\s+(?:nam|nữ|nu))?\\s*,?\\s*(\\d{1,2})\\s*(?:tháng\\s*tuổi|thang\\s*tuoi|tháng|thang)(?![\\p{L}\\p{N}])"
    );
    private static final Set<String> NON_SPECIFIC_QUESTION_TERMS = Set.of(
            "phac", "do", "dieu", "tri", "huong", "dan", "chan", "doan", "phan", "biet",
            "can", "lam", "sang", "xet", "nghiem", "de", "xuat", "goi", "y", "tu", "van",
            "khang", "sinh", "thuoc", "lieu", "dung", "tuong", "tac", "an", "toan", "luu",
            "benh", "nhan", "nguoi", "truong", "hop", "tinh", "trang", "trieu", "chung",
            "ho", "so", "nay", "hien", "tai", "tiep", "theo", "cua", "cho", "trong",
            "voi", "khi", "neu", "thi", "la", "gi", "nao", "nen", "hay", "toi",
            "bac", "si", "giup", "mot", "ve", "khong", "co", "the", "sao"
    );
    private static final Set<String> EMPTY_MARKERS = Set.of(
            "không", "khong", "không có", "khong co", "không rõ", "khong ro",
            "chưa rõ", "chua ro", "chưa ghi nhận", "chua ghi nhan",
            "none", "null", "n/a", "chưa có", "chua co", "-"
    );

    private final ObjectMapper objectMapper;

    @Autowired
    public ClinicalContextDecomposer(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper != null ? objectMapper : new ObjectMapper();
    }

    public ClinicalContextDecomposer() {
        this(new ObjectMapper());
    }

    public record DecomposedClinicalContext(
            String cleanQuestion,
            List<String> prescribedDrugs,
            List<String> allergies,
            List<String> icd10Codes,
            String symptoms,
            String diagnosis,
            String clinicalNotes,
            String medicalHistory,
            String vitals,
            String retrievalQuery,
            Integer patientAgeYears
    ) {
        public DecomposedClinicalContext(
                String cleanQuestion,
                List<String> prescribedDrugs,
                List<String> allergies,
                List<String> icd10Codes,
                String symptoms,
                String diagnosis,
                String clinicalNotes,
                String medicalHistory,
                String vitals,
                String retrievalQuery
        ) {
            this(cleanQuestion, prescribedDrugs, allergies, icd10Codes,
                    symptoms, diagnosis, clinicalNotes, medicalHistory, vitals, retrievalQuery, null);
        }

        public boolean isPediatric() {
            return patientAgeYears != null && patientAgeYears < 18;
        }
    }

    public DecomposedClinicalContext decompose(String rawQuestion, String pageData) {
        return decompose(rawQuestion, pageData, null, null, null);
    }

    public DecomposedClinicalContext decompose(
            String rawQuestion,
            String pageData,
            List<String> explicitDrugs,
            List<String> explicitAllergies,
            List<String> explicitIcd10Codes
    ) {
        String cleanQuestion = rawQuestion != null ? MULTISPACE_PATTERN.matcher(rawQuestion.trim()).replaceAll(" ") : "";

        LinkedHashSet<String> drugs = new LinkedHashSet<>();
        LinkedHashSet<String> allergies = new LinkedHashSet<>();
        LinkedHashSet<String> icd10s = new LinkedHashSet<>();

        String symptoms = "";
        String diagnosis = "";
        String clinicalNotes = "";
        String medicalHistory = "";
        String vitals = "";
        Integer patientAgeYears = null;

        if (pageData != null && !pageData.isBlank()) {
            String trimmed = pageData.trim();
            if (trimmed.startsWith("Dữ liệu ca khám:")) {
                trimmed = trimmed.substring("Dữ liệu ca khám:".length()).trim();
            }

            if (trimmed.startsWith("{") && trimmed.endsWith("}")) {
                JsonNode node = tryParseJson(trimmed);
                if (node != null && node.isObject()) {
                    symptoms = textField(node, "symptoms");
                    diagnosis = textField(node, "diagnosis");
                    clinicalNotes = textField(node, "clinicalNotes");
                    medicalHistory = textField(node, "medicalHistory");
                    String icdCode = textField(node, "icd10Code");
                    if (!icdCode.isBlank()) {
                        extractIcd10Into(icdCode.toUpperCase(Locale.ROOT), icd10s);
                    }
                    String allergyNotes = textField(node, "allergyNotes");
                    if (!allergyNotes.isBlank()) {
                        parseAllergySegment(allergyNotes, allergies);
                    }
                    String medsJson = textField(node, "prescribedDrugs");
                    if (!medsJson.isBlank()) {
                        parseDrugSegment(medsJson, drugs);
                    }
                    JsonNode medsArr = node.path("prescriptionItems");
                    if (medsArr.isArray()) {
                        for (JsonNode m : medsArr) {
                            String name = m.isTextual() ? m.asText() : textField(m, "medicineName");
                            if (!name.isBlank()) {
                                parseDrugSegment(name, drugs);
                            }
                        }
                    }
                    vitals = buildVitalsSummary(node);
                    patientAgeYears = extractAgeFromJson(node);
                }
            } else {
                String[] segments = trimmed.split("\\s*\\|\\s*|\\r?\\n");
                for (String seg : segments) {
                    if (seg == null || seg.isBlank()) {
                        continue;
                    }
                    int colonIdx = seg.indexOf(':');
                    if (colonIdx <= 0) {
                        continue;
                    }
                    String keyNorm = VietnameseSparseQueryBuilder.unaccentLower(seg.substring(0, colonIdx));
                    String val = seg.substring(colonIdx + 1).trim();
                    if (val.isBlank()) {
                        continue;
                    }

                    if (keyNorm.startsWith("trieu chung") || keyNorm.equals("symptoms")) {
                        symptoms = appendSegment(symptoms, val);
                    } else if (keyNorm.startsWith("chan doan") || keyNorm.equals("diagnosis")) {
                        diagnosis = appendSegment(diagnosis, val);
                    } else if (keyNorm.startsWith("benh su") || keyNorm.startsWith("dien tien") || keyNorm.equals("clinicalnotes")) {
                        clinicalNotes = appendSegment(clinicalNotes, val);
                    } else if (keyNorm.startsWith("di ung") || keyNorm.startsWith("allerg")) {
                        parseAllergySegment(val, allergies);
                    } else if (keyNorm.startsWith("tien su") || keyNorm.equals("medicalhistory")) {
                        medicalHistory = appendSegment(medicalHistory, val);
                    } else if (keyNorm.startsWith("sinh hieu") || keyNorm.startsWith("vitals")) {
                        vitals = appendSegment(vitals, val);
                    } else if (keyNorm.startsWith("thuoc dang chi dinh") || keyNorm.startsWith("don thuoc")
                            || keyNorm.startsWith("thuoc dang dung") || keyNorm.startsWith("prescribed")) {
                        parseDrugSegment(val, drugs);
                    } else if (keyNorm.startsWith("ma icd") || keyNorm.equals("icd10")) {
                        extractIcd10Into(val.toUpperCase(Locale.ROOT), icd10s);
                    } else if ((keyNorm.startsWith("benh nhan") || keyNorm.equals("patient") || keyNorm.startsWith("benh nhi") || keyNorm.equals("tuoi") || keyNorm.equals("age"))
                            && patientAgeYears == null) {
                        patientAgeYears = extractAgeFromSegment(val);
                    }
                    // Skip "Bệnh nhân: <name> (<gender>, <age>)" UI boilerplate from retrievalQuery
                }
            }
        }
        if (patientAgeYears == null) {
            patientAgeYears = extractAgeFromQuestion(cleanQuestion);
        }

        if (explicitDrugs != null) {
            for (String d : explicitDrugs) {
                if (d != null && !d.isBlank()) {
                    parseDrugSegment(d, drugs);
                }
            }
        }
        if (explicitAllergies != null) {
            for (String a : explicitAllergies) {
                if (a != null && !a.isBlank()) {
                    parseAllergySegment(a, allergies);
                }
            }
        }
        if (explicitIcd10Codes != null) {
            for (String code : explicitIcd10Codes) {
                if (code != null && !code.isBlank()) {
                    extractIcd10Into(code.trim().toUpperCase(Locale.ROOT), icd10s);
                }
            }
        }

        extractIcd10Into(cleanQuestion, icd10s);
        extractIcd10Into(diagnosis, icd10s);
        extractIcd10Into(medicalHistory, icd10s);

        List<String> retrievalParts = new ArrayList<>();
        if (!cleanQuestion.isBlank()) {
            retrievalParts.add(cleanQuestion);
        }
        if (!diagnosis.isBlank() && !containsIgnoreCase(cleanQuestion, diagnosis)) {
            retrievalParts.add(diagnosis);
        }
        if (!symptoms.isBlank() && !containsIgnoreCase(cleanQuestion, symptoms)) {
            retrievalParts.add(symptoms);
        }
        if (!icd10s.isEmpty()) {
            List<String> missingCodes = new ArrayList<>();
            for (String c : icd10s) {
                if (!containsIgnoreCase(cleanQuestion, c) && !containsIgnoreCase(diagnosis, c)) {
                    missingCodes.add(c);
                }
            }
            if (!missingCodes.isEmpty()) {
                retrievalParts.add(String.join(" ", missingCodes));
            }
        }

        String encounterQuery = MULTISPACE_PATTERN.matcher(String.join(" ", retrievalParts)).replaceAll(" ").trim();
        String retrievalQuery = shouldUseEncounterContext(cleanQuestion)
                ? encounterQuery
                : cleanQuestion;
        if (retrievalQuery.isBlank() && !clinicalNotes.isBlank()) {
            retrievalQuery = clinicalNotes;
        }

        return new DecomposedClinicalContext(
                cleanQuestion,
                List.copyOf(drugs),
                List.copyOf(allergies),
                List.copyOf(icd10s),
                symptoms,
                diagnosis,
                clinicalNotes,
                medicalHistory,
                vitals,
                retrievalQuery,
                patientAgeYears
        );
    }

    private static boolean shouldUseEncounterContext(String cleanQuestion) {
        if (cleanQuestion == null || cleanQuestion.isBlank()
                || ENCOUNTER_REFERENCE_PATTERN.matcher(VietnameseSparseQueryBuilder.unaccentLower(cleanQuestion)).find()) {
            return true;
        }
        if (ICD10_PATTERN.matcher(cleanQuestion.toUpperCase(Locale.ROOT)).find()) {
            return false;
        }
        long specificTerms = java.util.Arrays.stream(VietnameseSparseQueryBuilder.unaccentLower(cleanQuestion).split("\\s+"))
                .filter(term -> term.length() > 1)
                .filter(term -> !NON_SPECIFIC_QUESTION_TERMS.contains(term))
                .count();
        return specificTerms < 2;
    }

    private JsonNode tryParseJson(String raw) {
        try {
            return objectMapper.readTree(raw);
        } catch (Exception ignored) {
            return null;
        }
    }

    private static String textField(JsonNode node, String field) {
        JsonNode val = node.path(field);
        if (val.isMissingNode() || val.isNull()) {
            return "";
        }
        String text = val.asText("").trim();
        return "null".equalsIgnoreCase(text) ? "" : text;
    }

    private static String buildVitalsSummary(JsonNode node) {
        List<String> parts = new ArrayList<>();
        addVital(parts, "Huyết áp", textField(node, "bloodPressure"), "");
        addVital(parts, "Mạch", textField(node, "heartRate"), " lần/phút");
        addVital(parts, "Nhiệt độ", textField(node, "temperature"), "°C");
        addVital(parts, "SpO2", textField(node, "spo2"), "%");
        addVital(parts, "Cân nặng", textField(node, "weight"), "kg");
        return String.join(", ", parts);
    }

    private static void addVital(List<String> parts, String label, String value, String suffix) {
        if (!value.isBlank()) {
            parts.add(label + ": " + value + suffix);
        }
    }

    private static void parseDrugSegment(String rawSegment, Set<String> outDrugs) {
        if (rawSegment == null || rawSegment.isBlank()) {
            return;
        }
        for (String item : rawSegment.split("[;,]")) {
            String stripped = PAREN_NOTE_PATTERN.matcher(item).replaceAll(" ");
            stripped = DOSAGE_UNIT_PATTERN.matcher(stripped).replaceAll(" ");
            stripped = REGIMEN_WORD_PATTERN.matcher(stripped).replaceAll(" ");
            stripped = stripped.replaceAll("(?<=\\s|^)\\d+(?:[.,]\\d+)?(?=\\s|$)", " ");
            stripped = MULTISPACE_PATTERN.matcher(stripped).replaceAll(" ").trim();
            stripped = stripped.replaceAll("^[+\\-/\\s]+|[+\\-/\\s]+$", "").trim();

            if (stripped.length() < 3 || EMPTY_MARKERS.contains(VietnameseSparseQueryBuilder.unaccentLower(stripped))) {
                continue;
            }
            outDrugs.add(stripped);

            if (stripped.contains("+") || stripped.contains("/")) {
                for (String sub : stripped.split("[+/]")) {
                    String cleanSub = MULTISPACE_PATTERN.matcher(sub).replaceAll(" ").trim();
                    if (cleanSub.length() >= 3 && !EMPTY_MARKERS.contains(VietnameseSparseQueryBuilder.unaccentLower(cleanSub))) {
                        outDrugs.add(cleanSub);
                    }
                }
            }
        }
    }

    private static void parseAllergySegment(String rawSegment, Set<String> outAllergies) {
        if (rawSegment == null || rawSegment.isBlank()) {
            return;
        }
        for (String item : rawSegment.split("[;,]")) {
            String stripped = PAREN_NOTE_PATTERN.matcher(item).replaceAll(" ");
            stripped = MULTISPACE_PATTERN.matcher(stripped).replaceAll(" ").trim();
            String norm = VietnameseSparseQueryBuilder.unaccentLower(stripped);
            if (stripped.length() < 2 || EMPTY_MARKERS.contains(norm)) {
                continue;
            }
            outAllergies.add(stripped);
        }
    }

    private static void extractIcd10Into(String text, Set<String> outCodes) {
        if (text == null || text.isBlank()) {
            return;
        }
        Matcher m = ICD10_PATTERN.matcher(text);
        while (m.find()) {
            outCodes.add(m.group(1));
        }
    }

    private static String appendSegment(String existing, String addition) {
        if (existing == null || existing.isBlank()) {
            return addition;
        }
        return existing + "; " + addition;
    }

    private static boolean containsIgnoreCase(String container, String sub) {
        if (container == null || sub == null || sub.isBlank()) {
            return false;
        }
        return container.toLowerCase(Locale.ROOT).contains(sub.toLowerCase(Locale.ROOT));
    }

    private static Integer extractAgeFromJson(JsonNode node) {
        for (String field : List.of("patientAge", "age", "tuoi")) {
            JsonNode val = node.path(field);
            if (!val.isMissingNode() && !val.isNull()) {
                if (val.isInt() || val.isLong()) {
                    int parsed = val.asInt();
                    if (parsed >= 0 && parsed <= 130) {
                        return parsed;
                    }
                }
                Integer fromText = extractAgeFromSegment(val.asText(""));
                if (fromText != null) {
                    return fromText;
                }
            }
        }
        return null;
    }

    private static Integer extractAgeFromSegment(String text) {
        if (text == null || text.isBlank()) {
            return null;
        }
        Matcher ym = SEGMENT_AGE_YEARS_PATTERN.matcher(text);
        if (ym.find()) {
            int parsed = safeParseBoundedAge(ym.group(1), 130);
            if (parsed >= 0) {
                return parsed;
            }
        }
        Matcher mm = SEGMENT_AGE_MONTHS_PATTERN.matcher(text);
        if (mm.find()) {
            int months = safeParseBoundedAge(mm.group(1), 36);
            if (months >= 0) {
                return 0;
            }
        }
        if (text.trim().matches("\\d{1,3}")) {
            int raw = safeParseBoundedAge(text.trim(), 130);
            if (raw >= 0) {
                return raw;
            }
        }
        return null;
    }

    private static Integer extractAgeFromQuestion(String text) {
        if (text == null || text.isBlank()) {
            return null;
        }
        Matcher ym = QUESTION_AGE_YEARS_PATTERN.matcher(text);
        if (ym.find()) {
            int parsed = safeParseBoundedAge(ym.group(1), 130);
            if (parsed >= 0) {
                return parsed;
            }
        }
        Matcher mm = QUESTION_AGE_MONTHS_PATTERN.matcher(text);
        if (mm.find()) {
            int months = safeParseBoundedAge(mm.group(1), 36);
            if (months >= 0) {
                return 0;
            }
        }
        return null;
    }

    private static int safeParseBoundedAge(String raw, int maxInclusive) {
        try {
            int val = Integer.parseInt(raw);
            return (val >= 0 && val <= maxInclusive) ? val : -1;
        } catch (NumberFormatException ignored) {
            return -1;
        }
    }
}
