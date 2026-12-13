from app.models.dataset import load_golden_dataset, EvaluationCase

def test_load_golden_dataset_success():
    cases = load_golden_dataset()
    assert len(cases) >= 5
    for case in cases:
        assert isinstance(case, EvaluationCase)
        assert case.id.startswith("TC-")
        assert len(case.question) > 10
        assert len(case.ground_truth) > 10
        assert case.specialty in ["HO_HAP", "TIM_MACH", "NOI_TIET", "DUOC_LAM_SANG"]
