package com.careflow.ai.rag;

import org.springframework.stereotype.Component;

import java.text.Normalizer;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Builds PostgreSQL safe OR tsquery strings and trigram drug/entity terms from Vietnamese clinical queries.
 */
@Component
public class VietnameseSparseQueryBuilder {

    private static final int MAX_TSQUERY_TOKENS = 24;
    private static final int MAX_TRIGRAM_TERMS = 2;
    private static final Pattern COMBINING_MARKS = Pattern.compile("\\p{InCombiningDiacriticalMarks}+");
    private static final Pattern TOKEN_SPLIT = Pattern.compile("[^\\p{L}\\p{N}]+");
    private static final Pattern DRUG_LIKE_ENTITY = Pattern.compile("^[a-z][a-z\\-]{4,}$");

    private static final Set<String> NON_DRUG_TRIGRAM_TOKENS = Set.of(
            "mmol", "mmhg", "spo2", "curb", "hba1c", "egfr", "clcr", "bmi", "icd10",
            "copd", "gerd", "nsaid", "nsaids", "ddi", "byt", "vnage", "mgdl", "mlphut",
            "ast", "alt", "crp", "esr", "inr", "aptt", "nyha", "gold", "gina", "kdigo",
            "score", "test", "type", "stage", "grade", "ngay", "tuan", "thang", "hba",
            "ntprobnp", "ejection", "fraction", "hfref", "hfpef", "ascvd", "vasc",
            "hasbled", "wells", "geneva", "sofa", "qsofa", "nihss", "das28", "eular",
            "idsa", "nice", "mg", "mcg", "ml", "dl", "kg", "lan", "nam", "ldl", "hdl",
            "tsh", "ft4", "bnp", "acr", "ada", "esc", "aha", "acc", "who", "acg", "aga", "ats"
    );

    private static final Set<String> RAW_STOPWORDS = Set.of(
            "là", "của", "và", "các", "những", "một", "được", "cho", "với", "trong",
            "khi", "nào", "gì", "thế", "sao", "như", "vậy", "tôi", "mình", "hãy",
            "xin", "vui", "lòng", "giúp", "nhé", "ạ", "thì", "mà", "bị", "tại",
            "về", "từ", "để", "trên", "dưới", "hay", "hoặc", "có", "không", "nên",
            "cần", "phải", "bệnh", "nhân", "người", "hiện", "đang", "bác", "sĩ",
            "gợi", "ý", "tư", "vấn", "này", "kia", "đó", "đây", "vào", "ra", "theo",
            "bằng", "sau", "trước", "nếu", "cùng", "kèm", "loại", "dùng", "thuốc"
    );

    private static final Set<String> STOPWORDS_UNACCENTED;

    static {
        Set<String> accAndUnacc = new LinkedHashSet<>(RAW_STOPWORDS);
        for (String sw : RAW_STOPWORDS) {
            accAndUnacc.add(unaccentLower(sw));
        }
        STOPWORDS_UNACCENTED = Set.copyOf(accAndUnacc);
    }

    public static String unaccentLower(String text) {
        if (text == null) {
            return "";
        }
        String replaced = text.replace('đ', 'd').replace('Đ', 'd');
        String decomposed = Normalizer.normalize(replaced, Normalizer.Form.NFD);
        String stripped = COMBINING_MARKS.matcher(decomposed).replaceAll("");
        return stripped.toLowerCase(Locale.ROOT).replaceAll("\\s+", " ").trim();
    }

    public String buildOrTsQuery(String query) {
        if (query == null || query.isBlank()) {
            return "";
        }
        String[] parts = TOKEN_SPLIT.split(query.trim());
        LinkedHashSet<String> tokens = new LinkedHashSet<>();

        for (String raw : parts) {
            if (raw == null || raw.isBlank()) {
                continue;
            }
            String lower = raw.toLowerCase(Locale.ROOT).trim();
            String unacc = unaccentLower(lower);
            if (unacc.length() < 2) {
                continue;
            }
            if (STOPWORDS_UNACCENTED.contains(lower) || STOPWORDS_UNACCENTED.contains(unacc)) {
                continue;
            }
            String cleanAcc = sanitizeLexeme(lower);
            String cleanUnacc = sanitizeLexeme(unacc);
            if (cleanAcc.length() >= 2) {
                tokens.add(cleanAcc);
                if (tokens.size() >= MAX_TSQUERY_TOKENS) {
                    break;
                }
            }
            if (cleanUnacc.length() >= 2 && !cleanUnacc.equals(cleanAcc)) {
                tokens.add(cleanUnacc);
                if (tokens.size() >= MAX_TSQUERY_TOKENS) {
                    break;
                }
            }
        }
        return String.join(" | ", tokens);
    }

    public List<String> extractDrugOrEntityTerms(String query, List<String> prescribedDrugs) {
        LinkedHashSet<String> terms = new LinkedHashSet<>();

        if (prescribedDrugs != null) {
            for (String drug : prescribedDrugs) {
                String norm = unaccentLower(drug);
                if (norm.length() >= 3
                        && !STOPWORDS_UNACCENTED.contains(norm)
                        && !NON_DRUG_TRIGRAM_TOKENS.contains(norm)) {
                    terms.add(norm);
                }
                if (terms.size() >= MAX_TRIGRAM_TERMS) {
                    return new ArrayList<>(terms);
                }
            }
        }

        if (query != null && !query.isBlank()) {
            String[] parts = TOKEN_SPLIT.split(query.trim());
            for (String raw : parts) {
                if (raw == null || raw.isBlank()) {
                    continue;
                }
                String unacc = unaccentLower(raw);
                if (unacc.length() < 5
                        || STOPWORDS_UNACCENTED.contains(unacc)
                        || NON_DRUG_TRIGRAM_TOKENS.contains(unacc)) {
                    continue;
                }
                // Prioritize drug-like pure alphabetic Latin entities
                boolean hasNonAsciiInRaw = !raw.equalsIgnoreCase(unacc);
                if (!hasNonAsciiInRaw && DRUG_LIKE_ENTITY.matcher(unacc).matches()) {
                    terms.add(unacc);
                    if (terms.size() >= MAX_TRIGRAM_TERMS) {
                        break;
                    }
                }
            }
        }
        return new ArrayList<>(terms);
    }

    private String sanitizeLexeme(String token) {
        return token.replaceAll("[^\\p{L}\\p{N}_]", "");
    }
}
