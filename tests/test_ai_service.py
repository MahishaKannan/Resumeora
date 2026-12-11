"""
Gemini reliability and security tests (client requirements 13 and 14).
A fake Gemini client is used: no internet and no real API key.
"""

import os
import sys

import pytest
from google.genai import errors
from pydantic import BaseModel

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import services.ai_service as ai_service  # noqa: E402

FAKE_KEY = "FAKE-TEST-KEY-NOT-REAL"


class FakeClient:
    """Plays back a list of outcomes: text answers or exceptions, one per call."""

    def __init__(self, outcomes):
        self.models = self
        self.outcomes = list(outcomes) if isinstance(outcomes, list) else [outcomes]
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.outcomes.pop(0) if len(self.outcomes) > 1 else self.outcomes[0]
        if isinstance(outcome, Exception):
            raise outcome
        return type("Response", (), {"text": outcome})()


@pytest.fixture(autouse=True)
def fresh_session(monkeypatch):
    ai_service.reset_usage()
    sleeps = []
    monkeypatch.setattr(ai_service, "_sleep", sleeps.append)
    for name in ("GEMINI_MODEL", "GEMINI_FALLBACK_MODELS", "AI_SESSION_LIMIT"):
        monkeypatch.delenv(name, raising=False)
    yield sleeps
    ai_service.reset_usage()


def use(monkeypatch, outcomes, key=FAKE_KEY, settings=None):
    client = FakeClient(outcomes)
    values = {"GEMINI_API_KEY": key, **(settings or {})}
    monkeypatch.setattr(ai_service, "_read_secret", lambda name, default="": values.get(name) or default)
    monkeypatch.setattr(ai_service, "_get_client", lambda api_key: client)
    return client


def call(prompt="p"):
    return ai_service.generate_json(prompt=prompt, system_instruction="s", response_schema=None)


def quota():
    return errors.ClientError(429, {"error": {"message": "quota"}})


def busy():
    return errors.ServerError(503, {"error": {"message": "busy"}})


def test_success_returns_text_and_uses_the_model_and_settings(monkeypatch):
    client = use(monkeypatch, '{"summary": "ok"}')
    assert call() == '{"summary": "ok"}'
    assert client.calls[0]["model"] == ai_service.DEFAULT_MODEL
    assert client.calls[0]["config"].temperature == ai_service.TEMPERATURE
    assert client.calls[0]["config"].response_mime_type == "application/json"


@pytest.mark.parametrize("outcome, message", [
    (quota(), "usage limit"),
    (errors.ClientError(403, {"error": {"message": "denied"}}), "Check that your API key"),
    (errors.ClientError(404, {"error": {"message": "nope"}}), "code 404"),
    (busy(), "busy or unavailable"),
    (ConnectionError("offline"), "internet connection"),
    (TimeoutError("timed out"), "15 seconds"),
    ("", "empty answer"),
])
def test_every_failure_becomes_a_friendly_message(monkeypatch, outcome, message):
    use(monkeypatch, outcome)
    with pytest.raises(ai_service.AIServiceError) as info:
        call()
    assert message in str(info.value)
    assert FAKE_KEY not in str(info.value)  # the key never appears in messages


def test_missing_key_is_explained(monkeypatch):
    use(monkeypatch, "{}", key="")
    assert not ai_service.is_configured()
    with pytest.raises(ai_service.AIServiceError, match="No Gemini API key found"):
        call()


def test_missing_key_message_points_to_env_file(monkeypatch):
    use(monkeypatch, "{}", key="")
    with pytest.raises(ai_service.AIServiceError, match=r"\.env"):
        call()


def test_busy_server_is_retried_then_succeeds(monkeypatch, fresh_session):
    client = use(monkeypatch, [busy(), busy(), '{"a": 1}'])
    assert call() == '{"a": 1}'
    assert len(client.calls) == 3
    assert fresh_session == list(ai_service.RETRY_DELAYS)  # growing pauses: 1 s then 2 s
    assert {c["model"] for c in client.calls} == {ai_service.DEFAULT_MODEL}


def test_network_problem_is_retried(monkeypatch):
    client = use(monkeypatch, [ConnectionError("x"), '{"ok": true}'])
    assert call() == '{"ok": true}'
    assert len(client.calls) == 2


def test_timeout_is_retried(monkeypatch):
    client = use(monkeypatch, [TimeoutError("timed out"), '{"ok": true}'])
    assert call() == '{"ok": true}'
    assert len(client.calls) == 2


def test_missing_model_switches_to_the_next_model(monkeypatch):
    client = use(monkeypatch, [errors.ClientError(404, {"error": {"message": "gone"}}), '{"ok": 1}'])
    assert call() == '{"ok": 1}'
    assert [c["model"] for c in client.calls] == ai_service.get_model_chain()[:2]


def test_quota_switches_model_without_waiting(monkeypatch, fresh_session):
    client = use(monkeypatch, [quota(), '{"ok": 1}'])
    assert call() == '{"ok": 1}'
    assert client.calls[1]["model"] == ai_service.DEFAULT_FALLBACK_MODELS[0]
    assert fresh_session == []


def test_busy_model_switches_after_its_retries(monkeypatch):
    client = use(monkeypatch, [busy(), busy(), busy(), '{"ok": 1}'])
    assert call() == '{"ok": 1}'
    models = [c["model"] for c in client.calls]
    assert models[:3] == [ai_service.DEFAULT_MODEL] * 3
    assert models[3] == ai_service.DEFAULT_FALLBACK_MODELS[0]


def test_bad_key_is_not_retried(monkeypatch):
    client = use(monkeypatch, errors.ClientError(401, {"error": {"message": "bad"}}))
    with pytest.raises(ai_service.AIServiceError):
        call()
    assert len(client.calls) == 1


def test_all_models_failing_tries_each_model(monkeypatch):
    client = use(monkeypatch, errors.ClientError(404, {"error": {"message": "gone"}}))
    with pytest.raises(ai_service.AIServiceError):
        call()
    assert [c["model"] for c in client.calls] == ai_service.get_model_chain()


def test_model_chain_has_no_duplicates_and_starts_with_default():
    chain = ai_service.get_model_chain()
    assert chain[0] == ai_service.DEFAULT_MODEL
    assert len(chain) == len(set(chain))
    assert all(m.startswith("gemini-") for m in chain)


def test_model_chain_can_be_changed_in_settings(monkeypatch):
    use(monkeypatch, "{}", settings={"GEMINI_MODEL": "gemini-3.6-flash",
                                     "GEMINI_FALLBACK_MODELS": "gemini-3.6-flash, gemini-2.5-flash"})
    assert ai_service.get_model_chain() == ["gemini-3.6-flash", "gemini-2.5-flash"]


def test_repeated_identical_request_uses_the_cache(monkeypatch):
    client = use(monkeypatch, '{"a": 1}')
    call("same")
    call("same")
    assert len(client.calls) == 1
    assert ai_service.usage()[0] == 1


def test_different_requests_are_not_cached_together(monkeypatch):
    client = use(monkeypatch, '{"a": 1}')
    call("one")
    call("two")
    assert len(client.calls) == 2


def test_session_limit_blocks_extra_requests(monkeypatch):
    client = use(monkeypatch, '{"a": 1}', settings={"AI_SESSION_LIMIT": "2"})
    call("1")
    call("2")
    with pytest.raises(ai_service.AIServiceError, match="all 2 AI requests"):
        call("3")
    assert len(client.calls) == 2


def test_retries_count_as_one_use(monkeypatch):
    use(monkeypatch, [busy(), '{"a": 1}'])
    call()
    assert ai_service.usage()[0] == 1


def test_bad_session_limit_setting_falls_back_to_default(monkeypatch):
    use(monkeypatch, "{}", settings={"AI_SESSION_LIMIT": "lots"})
    assert ai_service.session_limit() == ai_service.DEFAULT_SESSION_LIMIT


def test_redact_hides_the_key(monkeypatch):
    use(monkeypatch, "{}")
    assert FAKE_KEY not in ai_service._redact(f"error with {FAKE_KEY} inside")


class Small(BaseModel):
    name: str


def test_generate_model_validates_the_answer(monkeypatch):
    use(monkeypatch, '{"name": "Asha"}')
    assert ai_service.generate_model("p", "s", Small).name == "Asha"


def test_generate_model_rejects_malformed_json_and_forgets_it(monkeypatch):
    client = use(monkeypatch, ['{"name": ', '{"name": "Asha"}'])
    with pytest.raises(ai_service.AIServiceError, match="incomplete or invalid"):
        ai_service.generate_model("p", "s", Small)
    assert ai_service.generate_model("p", "s", Small).name == "Asha"  # asks again, not cached
    assert len(client.calls) == 2


def test_generate_model_accepts_a_fake_ai_call():
    fake = lambda **kwargs: '{"name": "Ravi"}'  # noqa: E731
    assert ai_service.generate_model("p", "s", Small, ai_call=fake).name == "Ravi"


def test_env_variable_wins_over_secrets(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "ENV-FAKE-KEY")
    assert ai_service._read_secret("GEMINI_API_KEY") == "ENV-FAKE-KEY"
    assert ai_service.key_source() == "env"


def test_env_example_has_only_placeholders():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    text = open(os.path.join(root, ".env.example"), encoding="utf-8").read()
    assert "GEMINI_API_KEY=paste-your-gemini-api-key-here" in text
    assert "AIza" not in text


def test_gitignore_keeps_secrets_out_of_git():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    lines = open(os.path.join(root, ".gitignore"), encoding="utf-8").read().split()
    for entry in (".env", ".streamlit/secrets.toml", "!.env.example"):
        assert entry in lines
