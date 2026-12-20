from app.core.judge_llm import JudgeLLMService


def judge_with_backup(monkeypatch):
    judge = JudgeLLMService(provider="deepseek", api_key="test-primary")
    judge.judge_base_url = ""
    judge.deepseek_fallback_api_key = "test-backup"
    calls = []

    def call(url, key, model, label, prompt, **kwargs):
        calls.append((url, key, label))
        return "backup-result" if key == "test-backup" else None

    monkeypatch.setattr(judge, "_call_chat_completions", call)
    return judge, calls


def test_failed_primary_uses_backup(monkeypatch):
    judge, calls = judge_with_backup(monkeypatch)
    assert judge._call_deepseek("test") == "backup-result"
    assert [c[1] for c in calls] == ["test-primary", "test-backup"]
    assert calls[-1][2] == "DEEPSEEK_FALLBACK"


def test_successful_primary_does_not_use_backup(monkeypatch):
    judge, calls = judge_with_backup(monkeypatch)

    def success(*args, **kwargs):
        calls.append(args[1])
        return "primary-result"

    monkeypatch.setattr(judge, "_call_chat_completions", success)
    assert judge._call_deepseek("test") == "primary-result"
    assert calls == ["test-primary"]


def test_backup_never_sent_to_custom_endpoint(monkeypatch):
    judge, calls = judge_with_backup(monkeypatch)
    judge.judge_base_url = "https://custom.example/v1"
    assert judge._call_deepseek("test") is None
    assert [c[1] for c in calls] == ["test-primary"]


def test_identical_backup_is_not_retried(monkeypatch):
    judge, calls = judge_with_backup(monkeypatch)
    judge.deepseek_fallback_api_key = "test-primary"
    assert judge._call_deepseek("test") is None
    assert len(calls) == 1
