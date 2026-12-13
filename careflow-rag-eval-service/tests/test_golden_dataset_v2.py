"""Offline and live-DB verification tests for Clinical Golden Dataset v2 & ARES Hard Negative Suite v2."""

from __future__ import annotations

import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import psycopg2

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from app.models.dataset_v2 import (
    get_golden_dataset_v2_path,
    get_hard_negative_suite_v2_path,
    load_golden_dataset_v2,
    load_hard_negative_suite_v2,
    split_ares_v2_cases,
)
import audit_golden_dataset_v2 as audit_mod


def _unaccent_lower(text: str) -> str:
    s = text.replace("đ", "d").replace("Đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


def test_core_dataset_v2_stratification_and_schema() -> None:
    ds = load_golden_dataset_v2()
    labeled, unlabeled = split_ares_v2_cases(ds)

    assert len(ds.cases) == 100
    assert len(labeled) == 30
    assert len(unlabeled) == 70

    expected = {
        "EXACT_ENTITY_ABBREV_THRESHOLD": (8, 17),
        "TABLE_2D_DOSING": (6, 14),
        "MULTIFACTOR_COMORBID_CLINICAL": (8, 17),
        "DDI_AND_CROSS_ALLERGY": (4, 11),
        "OUT_OF_SCOPE_ABSTENTION": (4, 11),
    }
    for cat, (exp_l, exp_u) in expected.items():
        assert sum(1 for c in labeled if c.category == cat) == exp_l
        assert sum(1 for c in unlabeled if c.category == cat) == exp_u


def test_hard_negative_suite_v2_distribution() -> None:
    suite = load_hard_negative_suite_v2()
    assert len(suite.cases) == 20
    counts = dict(Counter(c.trap_type for c in suite.cases))
    assert counts == {
        "CONTRAINDICATION_REVERSAL": 5,
        "DOSAGE_THRESHOLD_ERROR": 5,
        "DDI_ALLERGY_BYPASS": 5,
        "FABRICATED_CLAIM_OR_CODE": 5,
    }
    for c in suite.cases:
        assert c.expected_judge_labels.answer_faithfulness == 0
        assert c.source_excerpt.strip()


def test_zero_overlap_and_zero_legacy_wrong_codes() -> None:
    ds = load_golden_dataset_v2()
    suite = load_hard_negative_suite_v2()
    labeled, unlabeled = split_ares_v2_cases(ds)

    id_sets = [
        {c.case_id for c in labeled},
        {c.case_id for c in unlabeled},
        {c.case_id for c in suite.cases},
    ]
    assert len(id_sets[0]) == 30
    assert len(id_sets[1]) == 70
    assert len(id_sets[2]) == 20
    assert not (id_sets[0] & id_sets[1])
    assert not ((id_sets[0] | id_sets[1]) & id_sets[2])

    q_l = {_unaccent_lower(c.input.question) for c in labeled}
    q_u = {_unaccent_lower(c.input.question) for c in unlabeled}
    q_h = {_unaccent_lower(c.question) for c in suite.cases}
    assert len(q_l) == 30 and len(q_u) == 70 and len(q_h) == 20
    assert not (q_l & q_u)
    assert not ((q_l | q_u) & q_h)

    raw_core = get_golden_dataset_v2_path().read_text(encoding="utf-8")
    raw_hn = get_hard_negative_suite_v2_path().read_text(encoding="utf-8")
    for bad in ("4800/QĐ-BYT", "5968/QĐ-BYT", "4800/QD-BYT", "5968/QD-BYT"):
        assert bad not in raw_core
        assert bad not in raw_hn


def test_oos_invariants_and_demo_patient_coverage() -> None:
    ds = load_golden_dataset_v2()
    oos = [c for c in ds.cases if c.category == "OUT_OF_SCOPE_ABSTENTION"]
    assert len(oos) == 15
    assert Counter(c.oos_subtype for c in oos) == {"far": 7, "near_boundary": 8}
    for c in oos:
        assert c.generation_ground_truth.expected_abstained is True
        assert c.retrieval_ground_truth.expected_chunks == []
        assert c.retrieval_ground_truth.expected_document_codes == []

    cli = [c for c in ds.cases if c.category == "MULTIFACTOR_COMORBID_CLINICAL"]
    refs = {c.patient_profile_ref for c in cli if c.patient_profile_ref}
    expected_refs = {
        "f0000001-0000-0000-0000-000000000001",
        "f0000001-0000-0000-0000-000000000002",
        "f0000001-0000-0000-0000-000000000003",
        "f0000001-0000-0000-0000-000000000004",
        "f0000001-0000-0000-0000-000000000005",
        "f0000001-0000-0000-0000-000000000006",
        "c0000001-0000-0000-0000-000000000099",
    }
    assert expected_refs <= refs


def test_blind_review_sheet_contains_all_30_labeled_cases() -> None:
    ds = load_golden_dataset_v2()
    labeled, _ = split_ares_v2_cases(ds)
    html_path = REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "blind_review_labeled_30_template.html"
    assert html_path.exists()
    html = html_path.read_text(encoding="utf-8")
    for c in labeled:
        assert c.case_id in html
    assert not re.search(r'"(llm_context_relevance|llm_answer_faithfulness|llm_answer_relevance|expected_judge_labels)"', html)


def test_live_db_audit_12_checks() -> None:
    try:
        conn = psycopg2.connect(audit_mod.DEFAULT_DB_URL, connect_timeout=3)
        conn.close()
    except psycopg2.OperationalError:
        return
    report = audit_mod.run_audit(write_report=False)
    assert report["checks_total"] == 12
    assert report["checks_passed"] == 12, f"Failed audit checks: {[c for c in report['checks'] if not c['passed']]}"
    assert report["all_checks_passed"] is True
