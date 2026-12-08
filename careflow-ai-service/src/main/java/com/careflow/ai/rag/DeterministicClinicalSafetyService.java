package com.careflow.ai.rag;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Track-1 Deterministic Clinical Safety SQL Engine querying Layer-2 PostgreSQL tables:
 * clinical_ddi_rules (701 pairs), clinical_allergy_groups (6 cross-reactivity groups),
 * and clinical_icd10_dictionary (15,844 MoH disease codes).
 */
@Service
@Slf4j
public class DeterministicClinicalSafetyService {

    private static final Pattern INLINE_ALLERGY_PATTERN = Pattern.compile(
            "(?iuU)(?:dị ứng|di ung|phản vệ|phan ve)\\s+(?:với|nhóm|thuốc|voi|nhom|thuoc)?\\s*"
                    + "([\\p{L}\\p{N}+\\-\\s]{3,40}?)(?=[.,;?!]|\\s+(?:và|nhưng|đang|kèm|thì|có|nên|khi|nếu|cần)(?![\\p{L}\\p{N}])|$)"
    );
    private static final Pattern ICD_LOOKUP_HINT = Pattern.compile(
            "(?iuU)(?<![\\p{L}\\p{N}])(?:icd|icd-10|icd10|mã bệnh|ma benh|mã|ma)(?![\\p{L}\\p{N}])"
    );
    private static final Set<String> PEDIATRIC_CONTRAINDICATED_FQ = Set.of(
            "levofloxacin", "moxifloxacin", "ciprofloxacin", "ofloxacin", "norfloxacin", "gemifloxacin"
    );
    private static final Set<String> UNDER8_CONTRAINDICATED_TETRA = Set.of(
            "doxycycline", "doxycyclin", "tetracycline", "tetracyclin", "minocycline"
    );
    private static final Pattern GUIDANCE_FQ_OPTION_PATTERN = Pattern.compile(
            "(?iu)\\s*(?:hoặc|or)\\s*(?:Fluoroquinolon\\s*(?:hô\\s*hấp)?|Quinolon\\s*(?:hô\\s*hấp)?)(?:\\s*\\([^)]*\\))?"
    );

    private static final Map<String, String> VN_EN_ALIASES = buildAliasMap();

    public record DdiAlert(
            int stt,
            String drug1,
            String drug2,
            String severity,
            String mechanism,
            String consequence,
            String management,
            String sourceCode
    ) {
    }

    public record AllergyAlert(
            String groupCode,
            String groupName,
            String matchedAllergy,
            String matchedDrug,
            String relationType,
            String severity,
            List<String> safeAlternatives,
            String clinicalGuidance,
            String sourceReference
    ) {
    }

    public record Icd10Match(
            String icd10Code,
            String diseaseNameVi,
            String diseaseNameEn,
            double score,
            String matchType
    ) {
    }

    public record DeterministicSafetyResult(
            List<DdiAlert> ddiAlerts,
            List<AllergyAlert> allergyAlerts,
            List<Icd10Match> icd10Matches,
            long latencyMs
    ) {
        public static DeterministicSafetyResult empty(long latencyMs) {
            return new DeterministicSafetyResult(List.of(), List.of(), List.of(), latencyMs);
        }

        public boolean hasCriticalSafetyFindings() {
            if (ddiAlerts != null && !ddiAlerts.isEmpty()) {
                return true;
            }
            if (allergyAlerts != null) {
                for (AllergyAlert alert : allergyAlerts) {
                    if ("DIRECT_CONTRAINDICATED".equals(alert.relationType())
                            || "CROSS_REACTIVE_CAUTION".equals(alert.relationType())) {
                        return true;
                    }
                }
            }
            return false;
        }

        public boolean hasExactIcd10LookupHit(ClinicalContextDecomposer.DecomposedClinicalContext ctx) {
            if (ctx == null || ctx.icd10Codes() == null || ctx.icd10Codes().isEmpty() || icd10Matches == null) {
                return false;
            }
            boolean explicitLookup = ICD_LOOKUP_HINT.matcher(ctx.cleanQuestion() != null ? ctx.cleanQuestion() : "").find();
            return explicitLookup && icd10Matches.stream().anyMatch(m -> "EXACT_CODE".equals(m.matchType()));
        }

        public boolean shouldOverrideAbstention(ClinicalContextDecomposer.DecomposedClinicalContext ctx) {
            return hasCriticalSafetyFindings() || hasExactIcd10LookupHit(ctx);
        }
    }

    private final JdbcTemplate jdbcTemplate;
    private final ObjectMapper objectMapper;
    private volatile Set<String> cachedKnownDdiDrugs;

    @Autowired
    public DeterministicClinicalSafetyService(
            @Autowired(required = false) JdbcTemplate jdbcTemplate,
            ObjectMapper objectMapper
    ) {
        this.jdbcTemplate = jdbcTemplate;
        this.objectMapper = objectMapper != null ? objectMapper : new ObjectMapper();
    }

    public DeterministicClinicalSafetyService() {
        this(null, new ObjectMapper());
    }

    public DeterministicSafetyResult evaluate(ClinicalContextDecomposer.DecomposedClinicalContext ctx) {
        if (ctx == null || jdbcTemplate == null) {
            return DeterministicSafetyResult.empty(0L);
        }

        long t0 = System.nanoTime();
        List<String> drugsForDdi = resolveDrugsForChecking(ctx);
        List<DdiAlert> ddiAlerts = queryDdiAlerts(drugsForDdi);

        List<String> allergiesToCheck = resolveAllergiesForChecking(ctx);
        List<String> drugsForAllergy = resolveDrugsForAllergyChecking(ctx, allergiesToCheck);
        List<AllergyAlert> allergyAlerts = applyPatientAgeSafetyFilter(
                queryAllergyAlerts(allergiesToCheck, drugsForAllergy),
                ctx.patientAgeYears()
        );

        List<Icd10Match> icd10Matches = queryIcd10Matches(ctx);
        long latencyMs = (System.nanoTime() - t0) / 1_000_000L;

        return new DeterministicSafetyResult(ddiAlerts, allergyAlerts, icd10Matches, latencyMs);
    }

    List<AllergyAlert> applyPatientAgeSafetyFilter(List<AllergyAlert> alerts, Integer patientAgeYears) {
        if (alerts == null || alerts.isEmpty() || patientAgeYears == null || patientAgeYears >= 18) {
            return alerts != null ? alerts : List.of();
        }
        List<AllergyAlert> filtered = new ArrayList<>(alerts.size());
        for (AllergyAlert a : alerts) {
            List<String> safe = new ArrayList<>();
            boolean removedFq = false;
            boolean removedTetra = false;
            if (a.safeAlternatives() != null) {
                for (String alt : a.safeAlternatives()) {
                    String canon = canonicalizeDrug(alt);
                    if (PEDIATRIC_CONTRAINDICATED_FQ.contains(canon)) {
                        removedFq = true;
                        continue;
                    }
                    if (patientAgeYears < 8 && UNDER8_CONTRAINDICATED_TETRA.contains(canon)) {
                        removedTetra = true;
                        continue;
                    }
                    safe.add(alt);
                }
            }
            String guidance = a.clinicalGuidance() != null ? a.clinicalGuidance() : "";
            boolean mentionsFq = removedFq || guidance.toLowerCase(Locale.ROOT).contains("fluoroquinolon");
            if (mentionsFq || removedTetra) {
                guidance = GUIDANCE_FQ_OPTION_PATTERN.matcher(guidance).replaceAll("");
                if (!guidance.contains("LƯU Ý NHI KHOA")) {
                    String extra = patientAgeYears < 8
                            ? " và Doxycyclin/Tetracyclin ở trẻ < 8 tuổi"
                            : "";
                    guidance = guidance + String.format(
                            " [LƯU Ý NHI KHOA — Bệnh nhi %d tuổi]: Chống chỉ định Fluoroquinolon ở trẻ em < 18 tuổi%s; ưu tiên lựa chọn an toàn phù hợp lứa tuổi.",
                            patientAgeYears, extra
                    );
                }
            }
            filtered.add(new AllergyAlert(
                    a.groupCode(),
                    a.groupName(),
                    a.matchedAllergy(),
                    a.matchedDrug(),
                    a.relationType(),
                    a.severity(),
                    List.copyOf(safe),
                    guidance,
                    a.sourceReference()
            ));
        }
        return List.copyOf(filtered);
    }

    public static String canonicalizeDrug(String raw) {
        if (raw == null) {
            return "";
        }
        String norm = VietnameseSparseQueryBuilder.unaccentLower(raw);
        if (norm.isBlank()) {
            return "";
        }
        return VN_EN_ALIASES.getOrDefault(norm, norm);
    }

    private List<String> resolveDrugsForChecking(ClinicalContextDecomposer.DecomposedClinicalContext ctx) {
        LinkedHashSet<String> resolved = new LinkedHashSet<>();
        if (ctx.prescribedDrugs() != null) {
            for (String drug : ctx.prescribedDrugs()) {
                String canon = canonicalizeDrug(drug);
                if (!canon.isBlank()) {
                    resolved.add(canon);
                }
            }
        }

        String questionNorm = VietnameseSparseQueryBuilder.unaccentLower(ctx.cleanQuestion());
        if (!questionNorm.isBlank()) {
            for (String token : loadKnownDdiTokens()) {
                if (token.length() >= 4 && containsWholeTerm(questionNorm, token)) {
                    resolved.add(canonicalizeDrug(token));
                }
            }
        }
        return new ArrayList<>(resolved);
    }

    List<String> resolveDrugsForAllergyChecking(
            ClinicalContextDecomposer.DecomposedClinicalContext ctx,
            List<String> allergiesToCheck
    ) {
        if (ctx == null) {
            return List.of();
        }
        LinkedHashSet<String> resolved = new LinkedHashSet<>();
        if (ctx.prescribedDrugs() != null && !ctx.prescribedDrugs().isEmpty()) {
            for (String drug : ctx.prescribedDrugs()) {
                String canon = canonicalizeDrug(drug);
                if (!canon.isBlank()) {
                    resolved.add(canon);
                }
            }
            return new ArrayList<>(resolved);
        }

        String rawQuestion = ctx.cleanQuestion() != null ? ctx.cleanQuestion() : "";
        String withoutInlineAllergy = INLINE_ALLERGY_PATTERN.matcher(rawQuestion).replaceAll(" ");
        String strippedNorm = VietnameseSparseQueryBuilder.unaccentLower(withoutInlineAllergy);
        if (strippedNorm.isBlank()) {
            return List.of();
        }

        Set<String> allergyTokens = new LinkedHashSet<>();
        if (allergiesToCheck != null) {
            for (String allergy : allergiesToCheck) {
                String normAllergy = VietnameseSparseQueryBuilder.unaccentLower(allergy);
                if (!normAllergy.isBlank()) {
                    allergyTokens.add(normAllergy);
                    String wholeCanon = canonicalizeDrug(normAllergy);
                    if (!wholeCanon.isBlank()) {
                        allergyTokens.add(wholeCanon);
                    }
                    for (String tok : normAllergy.split("[^a-z0-9\\-]+")) {
                        if (!tok.isBlank()) {
                            allergyTokens.add(tok);
                            String tokCanon = canonicalizeDrug(tok);
                            if (!tokCanon.isBlank()) {
                                allergyTokens.add(tokCanon);
                            }
                        }
                    }
                }
            }
        }

        for (String token : loadKnownDdiTokens()) {
            if (token.length() < 4 || !containsWholeTerm(strippedNorm, token)) {
                continue;
            }
            String canon = canonicalizeDrug(token);
            if (allergyTokens.contains(token) || allergyTokens.contains(canon)) {
                continue;
            }
            resolved.add(canon);
        }
        return new ArrayList<>(resolved);
    }

    private List<String> resolveAllergiesForChecking(ClinicalContextDecomposer.DecomposedClinicalContext ctx) {
        LinkedHashSet<String> resolved = new LinkedHashSet<>();
        if (ctx.allergies() != null) {
            for (String a : ctx.allergies()) {
                String norm = VietnameseSparseQueryBuilder.unaccentLower(a);
                if (!norm.isBlank()) {
                    resolved.add(norm);
                }
            }
        }
        if (ctx.cleanQuestion() != null && !ctx.cleanQuestion().isBlank()) {
            Matcher m = INLINE_ALLERGY_PATTERN.matcher(ctx.cleanQuestion());
            while (m.find()) {
                String phrase = VietnameseSparseQueryBuilder.unaccentLower(m.group(1));
                if (phrase.length() >= 3) {
                    resolved.add(phrase);
                }
            }
        }
        return new ArrayList<>(resolved);
    }

    private Set<String> loadKnownDdiTokens() {
        Set<String> cached = cachedKnownDdiDrugs;
        if (cached != null) {
            return cached;
        }
        try {
            Set<String> tokens = new LinkedHashSet<>();
            List<Map<String, Object>> rows = jdbcTemplate.queryForList(
                    "SELECT drug_1_norm, drug_2_norm, drug_1_aliases::text AS a1, drug_2_aliases::text AS a2 FROM public.clinical_ddi_rules"
            );
            for (Map<String, Object> row : rows) {
                addTokenIfPresent(tokens, row.get("drug_1_norm"));
                addTokenIfPresent(tokens, row.get("drug_2_norm"));
                parseJsonStringList(row.get("a1")).forEach(t -> addTokenIfPresent(tokens, t));
                parseJsonStringList(row.get("a2")).forEach(t -> addTokenIfPresent(tokens, t));
            }
            Set<String> frozen = Collections.unmodifiableSet(tokens);
            cachedKnownDdiDrugs = frozen;
            return frozen;
        } catch (Exception e) {
            log.debug("Could not preload DDI drug tokens ({}): {}", e.getClass().getSimpleName(), e.getMessage());
            return Set.of();
        }
    }

    private void addTokenIfPresent(Set<String> out, Object raw) {
        if (raw == null) {
            return;
        }
        String norm = VietnameseSparseQueryBuilder.unaccentLower(raw.toString());
        if (norm.length() >= 4) {
            out.add(norm);
        }
    }

    private List<DdiAlert> queryDdiAlerts(List<String> drugs) {
        if (drugs == null || drugs.size() < 2) {
            return List.of();
        }

        Map<Integer, DdiAlert> deduplicated = new LinkedHashMap<>();
        for (int i = 0; i < drugs.size(); i++) {
            for (int j = i + 1; j < drugs.size(); j++) {
                String d1 = drugs.get(i);
                String d2 = drugs.get(j);
                if (d1.equals(d2)) {
                    continue;
                }
                List<DdiAlert> hits = queryDdiPairExact(d1, d2);
                if (hits.isEmpty()) {
                    hits = queryDdiPairTrigram(d1, d2);
                }
                for (DdiAlert alert : hits) {
                    deduplicated.putIfAbsent(alert.stt(), alert);
                }
            }
        }
        return new ArrayList<>(deduplicated.values());
    }

    private List<DdiAlert> queryDdiPairExact(String d1, String d2) {
        try {
            String j1 = toJsonArrayLiteral(d1);
            String j2 = toJsonArrayLiteral(d2);
            String sql = """
                    SELECT stt, drug_1_raw, drug_2_raw, severity, mechanism, consequence, management, source_code
                    FROM public.clinical_ddi_rules
                    WHERE (drug_1_aliases @> cast(? as jsonb) AND drug_2_aliases @> cast(? as jsonb))
                       OR (drug_1_aliases @> cast(? as jsonb) AND drug_2_aliases @> cast(? as jsonb))
                    LIMIT 10
                    """;
            return jdbcTemplate.query(
                    sql,
                    (rs, rowNum) -> new DdiAlert(
                            rs.getInt("stt"),
                            rs.getString("drug_1_raw"),
                            rs.getString("drug_2_raw"),
                            rs.getString("severity"),
                            rs.getString("mechanism"),
                            rs.getString("consequence"),
                            rs.getString("management"),
                            rs.getString("source_code")
                    ),
                    j1, j2, j2, j1
            );
        } catch (Exception e) {
            log.warn("DDI exact lookup failed: {}", e.getMessage());
            return List.of();
        }
    }

    private List<DdiAlert> queryDdiPairTrigram(String d1, String d2) {
        try {
            String sql = """
                    SELECT stt, drug_1_raw, drug_2_raw, severity, mechanism, consequence, management, source_code
                    FROM public.clinical_ddi_rules
                    WHERE (similarity(drug_1_norm, ?) >= 0.78 AND similarity(drug_2_norm, ?) >= 0.78)
                       OR (similarity(drug_1_norm, ?) >= 0.78 AND similarity(drug_2_norm, ?) >= 0.78)
                    LIMIT 5
                    """;
            return jdbcTemplate.query(
                    sql,
                    (rs, rowNum) -> new DdiAlert(
                            rs.getInt("stt"),
                            rs.getString("drug_1_raw"),
                            rs.getString("drug_2_raw"),
                            rs.getString("severity"),
                            rs.getString("mechanism"),
                            rs.getString("consequence"),
                            rs.getString("management"),
                            rs.getString("source_code")
                    ),
                    d1, d2, d2, d1
            );
        } catch (Exception e) {
            log.debug("DDI trigram fallback skipped: {}", e.getMessage());
            return List.of();
        }
    }

    private List<AllergyAlert> queryAllergyAlerts(List<String> allergies, List<String> candidateDrugs) {
        if (allergies == null || allergies.isEmpty()) {
            return List.of();
        }

        Map<String, AllergyAlert> alerts = new LinkedHashMap<>();
        for (String allergy : allergies) {
            List<String> triggerCandidates = expandTriggerCandidates(allergy);
            List<Map<String, Object>> matchedGroups = List.of();
            for (String trigger : triggerCandidates) {
                matchedGroups = queryAllergyGroupsByTrigger(trigger);
                if (!matchedGroups.isEmpty()) {
                    break;
                }
            }
            if (matchedGroups.isEmpty()) {
                matchedGroups = queryAllergyGroupsByTrigram(allergy);
            }

            for (Map<String, Object> grp : matchedGroups) {
                String groupCode = str(grp.get("group_code"));
                String groupName = str(grp.get("group_name"));
                String sourceRef = str(grp.get("source_reference"));
                String severity = str(grp.get("cross_reactivity_severity"));
                String guidance = str(grp.get("clinical_guidance"));
                List<String> direct = parseJsonStringList(grp.get("direct_drugs"));
                List<String> cross = parseJsonStringList(grp.get("cross_drugs"));
                List<String> safe = parseJsonStringList(grp.get("safe_drugs"));

                boolean hitSpecificDrug = false;
                if (candidateDrugs != null) {
                    for (String drug : candidateDrugs) {
                        Set<String> variants = drugVariants(drug);
                        if (intersects(direct, variants)) {
                            String key = groupCode + ":DIRECT:" + drug;
                            alerts.putIfAbsent(key, new AllergyAlert(
                                    groupCode, groupName, allergy, drug,
                                    "DIRECT_CONTRAINDICATED", severity, safe, guidance, sourceRef
                            ));
                            hitSpecificDrug = true;
                        } else if (intersects(cross, variants)) {
                            String key = groupCode + ":CROSS:" + drug;
                            alerts.putIfAbsent(key, new AllergyAlert(
                                    groupCode, groupName, allergy, drug,
                                    "CROSS_REACTIVE_CAUTION", severity, safe, guidance, sourceRef
                            ));
                            hitSpecificDrug = true;
                        }
                    }
                }

                if (!hitSpecificDrug) {
                    String key = groupCode + ":PROFILE:" + allergy;
                    alerts.putIfAbsent(key, new AllergyAlert(
                            groupCode, groupName, allergy, "",
                            "ACTIVE_ALLERGY_PROFILE", severity, safe, guidance, sourceRef
                    ));
                }
            }
        }
        return new ArrayList<>(alerts.values());
    }

    private List<Map<String, Object>> queryAllergyGroupsByTrigger(String trigger) {
        try {
            String sql = """
                    SELECT group_code, group_name, source_reference, cross_reactivity_severity,
                           direct_contraindicated_drugs::text AS direct_drugs,
                           cross_reactive_drugs::text AS cross_drugs,
                           safe_alternatives::text AS safe_drugs,
                           clinical_guidance
                    FROM public.clinical_allergy_groups
                    WHERE allergy_triggers @> cast(? as jsonb)
                    """;
            return jdbcTemplate.queryForList(sql, toJsonArrayLiteral(trigger));
        } catch (Exception e) {
            log.warn("Allergy trigger lookup failed: {}", e.getMessage());
            return List.of();
        }
    }

    private List<Map<String, Object>> queryAllergyGroupsByTrigram(String allergyTerm) {
        try {
            String sql = """
                    SELECT group_code, group_name, source_reference, cross_reactivity_severity,
                           direct_contraindicated_drugs::text AS direct_drugs,
                           cross_reactive_drugs::text AS cross_drugs,
                           safe_alternatives::text AS safe_drugs,
                           clinical_guidance
                    FROM public.clinical_allergy_groups
                    WHERE triggers_search_text %> ?
                    ORDER BY word_similarity(?, triggers_search_text) DESC
                    LIMIT 3
                    """;
            return jdbcTemplate.queryForList(sql, allergyTerm, allergyTerm);
        } catch (Exception e) {
            log.debug("Allergy trigram fallback skipped: {}", e.getMessage());
            return List.of();
        }
    }

    private List<Icd10Match> queryIcd10Matches(ClinicalContextDecomposer.DecomposedClinicalContext ctx) {
        Map<String, Icd10Match> results = new LinkedHashMap<>();

        if (ctx.icd10Codes() != null) {
            for (String code : ctx.icd10Codes()) {
                try {
                    List<Icd10Match> exact = jdbcTemplate.query(
                            """
                            SELECT icd10_code, disease_name_vi, disease_name_en
                            FROM public.clinical_icd10_dictionary
                            WHERE lower(icd10_code) = lower(?)
                            LIMIT 1
                            """,
                            (rs, rowNum) -> new Icd10Match(
                                    rs.getString("icd10_code"),
                                    rs.getString("disease_name_vi"),
                                    rs.getString("disease_name_en"),
                                    1.0,
                                    "EXACT_CODE"
                            ),
                            code
                    );
                    for (Icd10Match m : exact) {
                        results.putIfAbsent(m.icd10Code(), m);
                    }
                } catch (Exception e) {
                    log.debug("ICD-10 exact lookup failed for {}: {}", code, e.getMessage());
                }
            }
        }

        String phrase = (ctx.diagnosis() != null && !ctx.diagnosis().isBlank())
                ? ctx.diagnosis()
                : ctx.symptoms();
        String normPhrase = VietnameseSparseQueryBuilder.unaccentLower(phrase);
        if (results.isEmpty() && normPhrase.length() >= 4) {
            try {
                List<Icd10Match> trgm = jdbcTemplate.query(
                        """
                        SELECT icd10_code, disease_name_vi, disease_name_en,
                               similarity(disease_name_vi_unaccent, ?) AS sim
                        FROM public.clinical_icd10_dictionary
                        WHERE disease_name_vi_unaccent % ?
                          AND similarity(disease_name_vi_unaccent, ?) >= 0.35
                        ORDER BY sim DESC
                        LIMIT 3
                        """,
                        (rs, rowNum) -> new Icd10Match(
                                rs.getString("icd10_code"),
                                rs.getString("disease_name_vi"),
                                rs.getString("disease_name_en"),
                                rs.getDouble("sim"),
                                "TRIGRAM_NAME"
                        ),
                        normPhrase, normPhrase, normPhrase
                );
                for (Icd10Match m : trgm) {
                    results.putIfAbsent(m.icd10Code(), m);
                }
            } catch (Exception e) {
                log.debug("ICD-10 trigram lookup failed: {}", e.getMessage());
            }
        }

        return new ArrayList<>(results.values());
    }

    private List<String> expandTriggerCandidates(String allergy) {
        LinkedHashSet<String> out = new LinkedHashSet<>();
        String canon = canonicalizeDrug(allergy);
        if (!canon.isBlank()) {
            out.add(canon);
        }
        String norm = VietnameseSparseQueryBuilder.unaccentLower(allergy);
        if (!norm.isBlank()) {
            out.add(norm);
        }
        for (String tok : norm.split("[^a-z0-9\\-]+")) {
            if (tok.length() >= 4) {
                out.add(tok);
                String tokCanon = canonicalizeDrug(tok);
                if (!tokCanon.isBlank()) {
                    out.add(tokCanon);
                }
            }
        }
        return new ArrayList<>(out);
    }

    private static Set<String> drugVariants(String drug) {
        LinkedHashSet<String> variants = new LinkedHashSet<>();
        String norm = VietnameseSparseQueryBuilder.unaccentLower(drug);
        String canon = canonicalizeDrug(drug);
        if (!norm.isBlank()) {
            variants.add(norm);
        }
        if (!canon.isBlank()) {
            variants.add(canon);
        }
        for (Map.Entry<String, String> entry : VN_EN_ALIASES.entrySet()) {
            if (entry.getValue().equals(canon) || entry.getKey().equals(norm)) {
                variants.add(entry.getKey());
                variants.add(entry.getValue());
            }
        }
        return variants;
    }

    private static boolean intersects(List<String> targetList, Set<String> variants) {
        if (targetList == null || targetList.isEmpty() || variants.isEmpty()) {
            return false;
        }
        for (String item : targetList) {
            String normItem = VietnameseSparseQueryBuilder.unaccentLower(item);
            String canonItem = canonicalizeDrug(item);
            if (variants.contains(normItem) || variants.contains(canonItem)) {
                return true;
            }
        }
        return false;
    }

    private static boolean containsWholeTerm(String haystack, String needle) {
        int idx = haystack.indexOf(needle);
        while (idx >= 0) {
            boolean leftOk = idx == 0 || !Character.isLetterOrDigit(haystack.charAt(idx - 1));
            int end = idx + needle.length();
            boolean rightOk = end == haystack.length() || !Character.isLetterOrDigit(haystack.charAt(end));
            if (leftOk && rightOk) {
                return true;
            }
            idx = haystack.indexOf(needle, idx + 1);
        }
        return false;
    }

    private List<String> parseJsonStringList(Object jsonObj) {
        if (jsonObj == null) {
            return List.of();
        }
        String text = jsonObj.toString().trim();
        if (text.isEmpty() || "[]".equals(text)) {
            return List.of();
        }
        try {
            return objectMapper.readValue(text, new TypeReference<>() {
            });
        } catch (Exception e) {
            return List.of();
        }
    }

    private String toJsonArrayLiteral(String singleValue) {
        try {
            return objectMapper.writeValueAsString(List.of(singleValue));
        } catch (Exception e) {
            return "[\"" + singleValue.replace("\"", "") + "\"]";
        }
    }

    private static String str(Object o) {
        return o != null ? o.toString() : "";
    }

    private static Map<String, String> buildAliasMap() {
        Map<String, String> map = new LinkedHashMap<>();
        map.put("amoxicilin", "amoxicillin");
        map.put("ampicilin", "ampicillin");
        map.put("penicilin", "penicillin");
        map.put("phenoxymethylpenicilin", "phenoxymethylpenicillin");
        map.put("oxacilin", "oxacillin");
        map.put("cefalexin", "cephalexin");
        map.put("cefuroxim", "cefuroxime");
        map.put("cefixim", "cefixime");
        map.put("cefpodoxim", "cefpodoxime");
        map.put("ceftriaxon", "ceftriaxone");
        map.put("cefotaxim", "cefotaxime");
        map.put("ceftazidim", "ceftazidime");
        map.put("cefepim", "cefepime");
        map.put("clarythromycin", "clarithromycin");
        map.put("spiramycin", "spiramycin");
        map.put("azithromycin", "azithromycin");
        map.put("erythromycin", "erythromycin");
        map.put("roxithromycin", "roxithromycin");
        map.put("ciprofloxacin", "ciprofloxacin");
        map.put("levofloxacin", "levofloxacin");
        map.put("moxifloxacin", "moxifloxacin");
        map.put("ofloxacin", "ofloxacin");
        map.put("omeprazol", "omeprazole");
        map.put("esomeprazol", "esomeprazole");
        map.put("pantoprazol", "pantoprazole");
        map.put("rabeprazol", "rabeprazole");
        map.put("lansoprazol", "lansoprazole");
        map.put("domperidon", "domperidone");
        map.put("fluconazol", "fluconazole");
        map.put("itraconazol", "itraconazole");
        map.put("voriconazol", "voriconazole");
        map.put("posaconazol", "posaconazole");
        map.put("ketoconazol", "ketoconazole");
        map.put("amlodipin", "amlodipine");
        map.put("nifedipin", "nifedipine");
        map.put("felodipin", "felodipine");
        map.put("lercanidipin", "lercanidipine");
        map.put("amiodaron", "amiodarone");
        map.put("metronidazol", "metronidazole");
        map.put("tinidazol", "tinidazole");
        map.put("acetaminophen", "paracetamol");
        map.put("albuterol", "salbutamol");
        map.put("ciclosporin", "cyclosporine");
        map.put("glibenclamid", "glibenclamide");
        map.put("gliclazid", "gliclazide");
        map.put("glimepirid", "glimepiride");
        map.put("cotrimoxazol", "cotrimoxazole");
        map.put("sulfamethoxazol", "sulfamethoxazole");
        map.put("sulfasalazin", "sulfasalazine");
        map.put("sulfadiazin", "sulfadiazine");
        return Collections.unmodifiableMap(map);
    }
}
