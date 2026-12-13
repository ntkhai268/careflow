package com.careflow.ai.rag;

import org.springframework.stereotype.Component;

import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Expands Vietnamese clinical abbreviations using strict word boundaries without overwriting original tokens.
 */
@Component
public class VietnameseClinicalAbbreviationExpander {

    private record Rule(String key, Pattern pattern, String expansion, boolean requiresGastricContext) {
    }

    private static final List<Rule> RULES = List.of(
            rule("THA", "THA", "tăng huyết áp", false, false),
            rule("ĐTĐ2", "ĐTĐ2|DTD2|T2DM", "đái tháo đường típ 2", true, false),
            rule("ĐTĐ", "ĐTĐ|DTD", "đái tháo đường", true, false),
            rule("VPCĐ", "VPCĐ|VPCD", "viêm phổi mắc phải cộng đồng", true, false),
            rule("CAP", "CAP", "viêm phổi mắc phải cộng đồng", false, false),
            rule("COPD", "COPD|BPTNMT", "bệnh phổi tắc nghẽn mạn tính", true, false),
            rule("HPQ", "HPQ", "hen phế quản", true, false),
            rule("CKD", "CKD|BTM", "bệnh thận mạn", true, false),
            rule("GERD", "GERD|TNDDTQ", "trào ngược dạ dày thực quản", true, false),
            rule("VLDDTT", "VLDDTT", "viêm loét dạ dày tá tràng", true, false),
            rule("HCMVM", "HCMVM|CCS", "hội chứng mạch vành mạn", true, false),
            rule("THK", "THK", "thoái hóa khớp", true, false),
            rule("VKDT", "VKDT", "viêm khớp dạng thấp", true, false),
            rule("TMH", "TMH", "tai mũi họng", true, false),
            rule("ClCr", "ClCr|CrCl", "độ thanh thải creatinin eGFR", true, false),
            rule("eGFR", "eGFR", "mức lọc cầu thận ClCr", true, false),
            rule("NSAID", "NSAIDs?", "thuốc chống viêm không steroid", true, false),
            rule("PPI", "PPI", "ức chế bơm proton", false, false),
            rule("ACEi", "ACEi|UCMC", "ức chế men chuyển", true, false),
            rule("ARB", "ARB|CTTA", "chẹn thụ thể angiotensin", false, false),
            rule("CCB", "CCB", "chẹn kênh canxi", false, false),
            rule("SGLT2i", "SGLT2i", "ức chế SGLT2", true, false),
            rule("SpO2", "SpO2", "độ bão hòa oxy máu", true, false),
            rule("HA", "HA", "huyết áp", false, false),
            rule("KS", "KS", "kháng sinh", false, false),
            rule("HP", "HP", "Helicobacter pylori", false, true)
    );

    private static final Set<String> GASTRIC_CONTEXT_MARKERS = Set.of(
            "da day", "viem loet", "trao nguoc", "gerd", "tieu hoa", "ta trang",
            "viem da day", "hp+", "hp(+)", "hp (+)", "hp (-)", "hp(-)", "am tinh", "duong tinh"
    );

    public record ExpansionResult(
            String originalQuery,
            String expandedQuery,
            Map<String, String> appliedExpansions
    ) {
    }

    public ExpansionResult expand(String query) {
        if (query == null || query.isBlank()) {
            return new ExpansionResult("", "", Map.of());
        }

        String trimmed = query.trim();
        String unaccentedLower = VietnameseSparseQueryBuilder.unaccentLower(trimmed);
        boolean hasGastricContext = GASTRIC_CONTEXT_MARKERS.stream().anyMatch(unaccentedLower::contains);

        Map<String, String> applied = new LinkedHashMap<>();
        LinkedHashSet<String> extraPhrases = new LinkedHashSet<>();

        for (Rule rule : RULES) {
            if (rule.requiresGastricContext() && !hasGastricContext) {
                continue;
            }
            Matcher matcher = rule.pattern().matcher(trimmed);
            if (matcher.find()) {
                applied.put(rule.key(), rule.expansion());
                if (!containsIgnoreCase(trimmed, rule.expansion())) {
                    extraPhrases.add(rule.expansion());
                }
            }
        }

        if (extraPhrases.isEmpty()) {
            return new ExpansionResult(trimmed, trimmed, Map.copyOf(applied));
        }

        String expanded = trimmed + " " + String.join(" ", extraPhrases);
        return new ExpansionResult(trimmed, expanded.trim(), Map.copyOf(applied));
    }

    private static Rule rule(String key, String regex, String expansion, boolean caseInsensitive, boolean gastricOnly) {
        int flags = Pattern.UNICODE_CHARACTER_CLASS | Pattern.UNICODE_CASE;
        if (caseInsensitive) {
            flags |= Pattern.CASE_INSENSITIVE;
        }
        Pattern compiled = Pattern.compile("(?<![\\p{L}\\p{N}])(?:" + regex + ")(?![\\p{L}\\p{N}])", flags);
        return new Rule(key, compiled, expansion, gastricOnly);
    }

    private static boolean containsIgnoreCase(String text, String needle) {
        return text.toLowerCase(Locale.ROOT).contains(needle.toLowerCase(Locale.ROOT));
    }
}
