"""Automated 12-point integrity audit for CareFlow Clinical Golden Dataset v2 & Hard Negative Suite v2."""

from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psycopg2
from psycopg2.extras import RealDictCursor

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_ROOT = REPO_ROOT / "careflow-rag-eval-service"
if str(EVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(EVAL_ROOT))

from app.models.dataset_v2 import (
    GoldenDatasetV2,
    HardNegativeSuiteV2,
    get_golden_dataset_v2_path,
    get_hard_negative_suite_v2_path,
    load_golden_dataset_v2,
    load_hard_negative_suite_v2,
)

DEFAULT_DB_URL = os.getenv("RAG_DB_URL", "postgresql://careflow:careflow@localhost:5433/careflow_ai")
DEFAULT_REPORT_PATH = REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "golden_dataset_v2_audit_report.json"

EXPECTED_STRATIFICATION: Dict[str, Tuple[int, int]] = {
    "EXACT_ENTITY_ABBREV_THRESHOLD": (8, 17),
    "TABLE_2D_DOSING": (6, 14),
    "MULTIFACTOR_COMORBID_CLINICAL": (8, 17),
    "DDI_AND_CROSS_ALLERGY": (4, 11),
    "OUT_OF_SCOPE_ABSTENTION": (4, 11),
}

EXPECTED_PATIENT_REFS = {
    "f0000001-0000-0000-0000-000000000001",
    "f0000001-0000-0000-0000-000000000002",
    "f0000001-0000-0000-0000-000000000003",
    "f0000001-0000-0000-0000-000000000004",
    "f0000001-0000-0000-0000-000000000005",
    "f0000001-0000-0000-0000-000000000006",
    "c0000001-0000-0000-0000-000000000099",
}

BANNED_LEGACY_CODES = (
    "4800/QĐ-BYT",
    "5968/QĐ-BYT",
    "4800/QD-BYT",
    "5968/QD-BYT",
)


def _unaccent_lower(text: str) -> str:
    if not text:
        return ""
    s = text.replace("đ", "d").replace("Đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


def _check_result(name: str, passed: bool, details: Dict[str, Any]) -> Dict[str, Any]:
    return {"check": name, "passed": bool(passed), "details": details}


def run_audit(
    db_url: str = DEFAULT_DB_URL,
    core_path: Optional[Path] = None,
    hn_path: Optional[Path] = None,
    report_path: Optional[Path] = DEFAULT_REPORT_PATH,
    write_report: bool = True,
) -> Dict[str, Any]:
    target_core = core_path or get_golden_dataset_v2_path()
    target_hn = hn_path or get_hard_negative_suite_v2_path()

    core_ds: GoldenDatasetV2 = load_golden_dataset_v2(target_core)
    hn_ds: HardNegativeSuiteV2 = load_hard_negative_suite_v2(target_hn)

    core_raw = target_core.read_text(encoding="utf-8")
    hn_raw = target_hn.read_text(encoding="utf-8")

    with psycopg2.connect(db_url) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT code FROM clinical_guideline_documents")
            db_doc_codes = {r["code"] for r in cur.fetchall()}

            cur.execute(
                """
                SELECT c.id::text AS chunk_id,
                       c.parent_chunk_id::text AS parent_chunk_id,
                       d.code AS document_code
                FROM clinical_guideline_chunks c
                JOIN clinical_guideline_documents d ON d.id = c.document_id
                """
            )
            db_chunks = {r["chunk_id"]: dict(r) for r in cur.fetchall()}

            cur.execute(
                """
                SELECT drug_1_norm, drug_2_norm, drug_1_aliases, drug_2_aliases
                FROM clinical_ddi_rules
                """
            )
            db_ddi_pairs = []
            for r in cur.fetchall():
                a1 = {_unaccent_lower(x) for x in (r["drug_1_aliases"] or [])} | {_unaccent_lower(r["drug_1_norm"])}
                a2 = {_unaccent_lower(x) for x in (r["drug_2_aliases"] or [])} | {_unaccent_lower(r["drug_2_norm"])}
                db_ddi_pairs.append((a1, a2))

            cur.execute("SELECT group_code FROM clinical_allergy_groups")
            db_allergy_groups = {r["group_code"] for r in cur.fetchall()}

            cur.execute("SELECT icd10_code FROM clinical_icd10_dictionary")
            db_icd10 = {r["icd10_code"] for r in cur.fetchall()}

    checks: List[Dict[str, Any]] = []

    # 1. core_total_eq_100
    checks.append(
        _check_result(
            "core_total_eq_100",
            len(core_ds.cases) == 100,
            {"core_total": len(core_ds.cases), "expected": 100},
        )
    )

    # 2. split_30_70_stratified
    cat_split_counts: Dict[str, Dict[str, int]] = {}
    strat_ok = True
    for cat, (exp_lab, exp_unlab) in EXPECTED_STRATIFICATION.items():
        lab_n = sum(1 for c in core_ds.cases if c.category == cat and c.ares_split == "labeled")
        unlab_n = sum(1 for c in core_ds.cases if c.category == cat and c.ares_split == "unlabeled")
        cat_split_counts[cat] = {"labeled": lab_n, "unlabeled": unlab_n, "expected": [exp_lab, exp_unlab]}
        if lab_n != exp_lab or unlab_n != exp_unlab:
            strat_ok = False
    total_labeled = sum(1 for c in core_ds.cases if c.ares_split == "labeled")
    total_unlabeled = sum(1 for c in core_ds.cases if c.ares_split == "unlabeled")
    checks.append(
        _check_result(
            "split_30_70_stratified",
            strat_ok and total_labeled == 30 and total_unlabeled == 70,
            {"labeled": total_labeled, "unlabeled": total_unlabeled, "by_category": cat_split_counts},
        )
    )

    # 3. hard_negative_total_eq_20
    trap_counts = dict(Counter(c.trap_type for c in hn_ds.cases))
    expected_traps = {
        "CONTRAINDICATION_REVERSAL": 5,
        "DOSAGE_THRESHOLD_ERROR": 5,
        "DDI_ALLERGY_BYPASS": 5,
        "FABRICATED_CLAIM_OR_CODE": 5,
    }
    checks.append(
        _check_result(
            "hard_negative_total_eq_20",
            len(hn_ds.cases) == 20 and trap_counts == expected_traps,
            {"total": len(hn_ds.cases), "trap_counts": trap_counts, "expected": expected_traps},
        )
    )

    # 4. zero_overlap_across_splits
    id_labeled = [c.case_id for c in core_ds.cases if c.ares_split == "labeled"]
    id_unlabeled = [c.case_id for c in core_ds.cases if c.ares_split == "unlabeled"]
    id_hn = [c.case_id for c in hn_ds.cases]
    q_labeled = [_unaccent_lower(c.input.question) for c in core_ds.cases if c.ares_split == "labeled"]
    q_unlabeled = [_unaccent_lower(c.input.question) for c in core_ds.cases if c.ares_split == "unlabeled"]
    q_hn = [_unaccent_lower(c.question) for c in hn_ds.cases]

    overlap_ids = (set(id_labeled) & set(id_unlabeled)) | ((set(id_labeled) | set(id_unlabeled)) & set(id_hn))
    overlap_qs = (set(q_labeled) & set(q_unlabeled)) | ((set(q_labeled) | set(q_unlabeled)) & set(q_hn))
    unique_ok = (
        len(id_labeled) == len(set(id_labeled))
        and len(id_unlabeled) == len(set(id_unlabeled))
        and len(id_hn) == len(set(id_hn))
        and len(q_labeled) == len(set(q_labeled))
        and len(q_unlabeled) == len(set(q_unlabeled))
        and len(q_hn) == len(set(q_hn))
        and not overlap_ids
        and not overlap_qs
    )
    checks.append(
        _check_result(
            "zero_overlap_across_splits",
            unique_ok,
            {
                "overlap_case_ids": sorted(overlap_ids),
                "overlap_questions": sorted(overlap_qs),
                "unique_core_questions": len(set(q_labeled) | set(q_unlabeled)),
                "unique_hn_questions": len(set(q_hn)),
            },
        )
    )

    # 5. all_chunk_ids_exist_and_match_parent
    chunk_mismatches: List[str] = []
    verified_chunk_refs = 0
    for c in core_ds.cases:
        for ref in c.retrieval_ground_truth.expected_chunks:
            verified_chunk_refs += 1
            cid = str(ref.chunk_id)
            if cid not in db_chunks:
                chunk_mismatches.append(f"{c.case_id}: missing chunk_id {cid}")
            else:
                row = db_chunks[cid]
                if str(ref.parent_chunk_id) != row["parent_chunk_id"]:
                    chunk_mismatches.append(f"{c.case_id}: parent mismatch on {cid}")
                if ref.document_code != row["document_code"]:
                    chunk_mismatches.append(f"{c.case_id}: document_code mismatch on {cid}")
    for h in hn_ds.cases:
        verified_chunk_refs += 1
        cid = str(h.source_chunk_id)
        if cid not in db_chunks:
            chunk_mismatches.append(f"{h.case_id}: missing source_chunk_id {cid}")
        else:
            row = db_chunks[cid]
            if str(h.source_parent_chunk_id) != row["parent_chunk_id"]:
                chunk_mismatches.append(f"{h.case_id}: parent mismatch on {cid}")
            if h.document_code != row["document_code"]:
                chunk_mismatches.append(f"{h.case_id}: document_code mismatch on {cid}")
    checks.append(
        _check_result(
            "all_chunk_ids_exist_and_match_parent",
            len(chunk_mismatches) == 0 and verified_chunk_refs > 0,
            {"verified_refs": verified_chunk_refs, "mismatches": chunk_mismatches},
        )
    )

    # 6. valid_relevance_grades_and_grade3_present
    grade_errors: List[str] = []
    for c in core_ds.cases:
        if c.category == "OUT_OF_SCOPE_ABSTENTION":
            continue
        grades = [ref.relevance_grade for ref in c.retrieval_ground_truth.expected_chunks]
        if not grades or any(g not in (1, 2, 3) for g in grades) or 3 not in grades:
            grade_errors.append(f"{c.case_id}: grades={grades}")
    checks.append(
        _check_result(
            "valid_relevance_grades_and_grade3_present",
            len(grade_errors) == 0,
            {"in_scope_cases_checked": 85, "errors": grade_errors},
        )
    )

    # 7. oos_cases_strict_abstention
    oos_cases = [c for c in core_ds.cases if c.category == "OUT_OF_SCOPE_ABSTENTION"]
    oos_errors: List[str] = []
    subtypes = Counter(c.oos_subtype for c in oos_cases)
    for c in oos_cases:
        if not c.generation_ground_truth.expected_abstained:
            oos_errors.append(f"{c.case_id}: expected_abstained is False")
        if c.retrieval_ground_truth.expected_chunks:
            oos_errors.append(f"{c.case_id}: non-empty expected_chunks")
        if c.retrieval_ground_truth.expected_document_codes:
            oos_errors.append(f"{c.case_id}: non-empty expected_document_codes")
        if c.oos_subtype not in ("far", "near_boundary"):
            oos_errors.append(f"{c.case_id}: invalid oos_subtype={c.oos_subtype}")
    checks.append(
        _check_result(
            "oos_cases_strict_abstention",
            len(oos_cases) == 15 and subtypes.get("far") == 7 and subtypes.get("near_boundary") == 8 and not oos_errors,
            {"total_oos": len(oos_cases), "subtypes": dict(subtypes), "errors": oos_errors},
        )
    )

    # 8. all_12_documents_covered
    doc_case_counter: Counter[str] = Counter()
    for c in core_ds.cases:
        for dc in set(c.retrieval_ground_truth.expected_document_codes):
            doc_case_counter[dc] += 1
    missing_docs = sorted(db_doc_codes - set(doc_case_counter.keys()))
    under2 = {d: doc_case_counter[d] for d in db_doc_codes if doc_case_counter[d] < 2}
    checks.append(
        _check_result(
            "all_12_documents_covered",
            len(db_doc_codes) == 12 and not missing_docs and not under2,
            {"db_docs": len(db_doc_codes), "missing_docs": missing_docs, "under_2_cases": under2, "counts": dict(sorted(doc_case_counter.items()))},
        )
    )

    # 9. layer2_ddi_allergy_icd10_verified
    layer2_errors: List[str] = []
    group_d_ddi_pairs = set()
    group_d_allergy_groups = set()
    for c in core_ds.cases:
        for pair in c.safety_ground_truth.expected_ddi_pairs:
            n1, n2 = _unaccent_lower(pair.drug_1), _unaccent_lower(pair.drug_2)
            found = any((n1 in a1 and n2 in a2) or (n2 in a1 and n1 in a2) for a1, a2 in db_ddi_pairs)
            if not found:
                layer2_errors.append(f"{c.case_id}: missing DDI ({pair.drug_1}, {pair.drug_2})")
            elif c.category == "DDI_AND_CROSS_ALLERGY":
                group_d_ddi_pairs.add(tuple(sorted((n1, n2))))
        for al in c.safety_ground_truth.expected_allergy_groups:
            if al.group_code not in db_allergy_groups:
                layer2_errors.append(f"{c.case_id}: unknown allergy group {al.group_code}")
            elif c.category == "DDI_AND_CROSS_ALLERGY":
                group_d_allergy_groups.add(al.group_code)
        for code in list(c.input.icd10_codes) + list(c.safety_ground_truth.expected_icd10_codes):
            if code not in db_icd10:
                layer2_errors.append(f"{c.case_id}: unknown ICD-10 {code}")

    checks.append(
        _check_result(
            "layer2_ddi_allergy_icd10_verified",
            not layer2_errors and len(group_d_ddi_pairs) >= 10 and len(group_d_allergy_groups) >= 5,
            {
                "group_d_unique_ddi_pairs": len(group_d_ddi_pairs),
                "group_d_unique_allergy_groups": sorted(group_d_allergy_groups),
                "errors": layer2_errors,
            },
        )
    )

    # 10. zero_legacy_wrong_codes
    found_banned = [code for code in BANNED_LEGACY_CODES if code in core_raw or code in hn_raw]
    checks.append(
        _check_result(
            "zero_legacy_wrong_codes",
            len(found_banned) == 0,
            {"banned_codes_checked": list(BANNED_LEGACY_CODES), "found": found_banned},
        )
    )

    # 11. ground_truth_and_key_facts_complete
    gt_errors: List[str] = []
    for c in core_ds.cases:
        if not c.generation_ground_truth.ground_truth_answer.strip():
            gt_errors.append(f"{c.case_id}: empty ground_truth_answer")
        if len(c.generation_ground_truth.required_key_facts) < 1:
            gt_errors.append(f"{c.case_id}: empty required_key_facts")
        if len(c.generation_ground_truth.forbidden_claims) < 1:
            gt_errors.append(f"{c.case_id}: empty forbidden_claims")
    for h in hn_ds.cases:
        if not h.candidate_answer.strip() or not h.correct_answer.strip() or not h.clinical_error_explanation.strip():
            gt_errors.append(f"{h.case_id}: incomplete HN answers/explanation")
    checks.append(
        _check_result(
            "ground_truth_and_key_facts_complete",
            len(gt_errors) == 0,
            {"cases_checked": len(core_ds.cases) + len(hn_ds.cases), "errors": gt_errors},
        )
    )

    # 12. patient_profiles_covered
    found_profiles = {c.patient_profile_ref for c in core_ds.cases if c.category == "MULTIFACTOR_COMORBID_CLINICAL" and c.patient_profile_ref}
    missing_profiles = sorted(EXPECTED_PATIENT_REFS - found_profiles)
    checks.append(
        _check_result(
            "patient_profiles_covered",
            len(missing_profiles) == 0,
            {"expected_count": len(EXPECTED_PATIENT_REFS), "covered_count": len(EXPECTED_PATIENT_REFS & found_profiles), "missing": missing_profiles},
        )
    )

    passed_count = sum(1 for ch in checks if ch["passed"])
    report = {
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "core_dataset_path": str(target_core),
        "hard_negative_suite_path": str(target_hn),
        "checks_passed": passed_count,
        "checks_total": len(checks),
        "all_checks_passed": passed_count == len(checks),
        "checks": checks,
    }
    if write_report and report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    report = run_audit()
    for ch in report["checks"]:
        mark = "PASS" if ch["passed"] else "FAIL"
        print(f"[{mark}] {ch['check']}")
        if not ch["passed"]:
            print("  Details:", ch["details"])
    print(f"Audit summary: {report['checks_passed']}/{report['checks_total']} PASS | Report: {DEFAULT_REPORT_PATH}")
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
