import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from ai_schemas import Metrics, OpicLevel
from core.config import get_settings
from tests.conftest import CONTEXT, LLM_JSON, QUESTION
from worker.llm.evaluate import (
    OUTPUT_SCHEMA,
    LlmEvaluation,
    LlmFailed,
    build_user_message,
    evaluate,
)

METRICS = Metrics(
    duration_sec=60, word_count=100, wpm=95, pause_ratio=0.3, long_pause_count=1, filler_count=3
)
SPEC_SCHEMA = (
    Path(__file__).parents[1] / "specs/001-demo-grading-web/contracts/llm_output.schema.json"
)


class FakeClient:
    """chat.completions.create 응답을 순서대로 돌려준다 (예외면 raise)."""

    def __init__(self, *outputs: object) -> None:
        self.outputs = list(outputs)
        self.calls: list[dict] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw: object) -> object:
        self.calls.append(kw)
        out = self.outputs.pop(0)
        if isinstance(out, Exception):
            raise out
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=out))])


def run(client: FakeClient) -> LlmEvaluation:
    return evaluate(
        QUESTION, "I go to Jeju last year", METRICS, OpicLevel.IM2, OpicLevel.IM3, CONTEXT,
        get_settings(), client,
    )


def test_schema_matches_spec_contract() -> None:
    spec = json.loads(SPEC_SCHEMA.read_text(encoding="utf-8"))
    spec.pop("$comment")
    assert spec == OUTPUT_SCHEMA


def test_schema_has_no_level_field() -> None:
    assert "level" not in json.dumps(OUTPUT_SCHEMA)


def test_user_message_contains_inputs_and_fixed_level() -> None:
    msg = json.loads(
        build_user_message(QUESTION, "hello", METRICS, OpicLevel.IM2, OpicLevel.IM3, CONTEXT)
    )
    assert msg["question"] == {"type": "past_experience", "text": QUESTION.text}
    assert msg["transcript"] == "hello"
    assert msg["metrics"]["wpm"] == 95
    assert msg["estimated_level"] == "IM2"
    assert msg["model_answer_level"] == "IM3"
    assert msg["learner"]["self_level"] == 3


def test_evaluate_ok_uses_strict_schema_and_model() -> None:
    client = FakeClient(json.dumps(LLM_JSON))
    ev = run(client)
    assert ev.scores.task_completion == 4
    call = client.calls[0]
    assert call["model"] == get_settings().openai_feedback_model
    assert call["response_format"]["json_schema"]["strict"] is True


def test_model_option_and_reasoning_effort() -> None:
    from core.model_catalog import load_catalog

    client = FakeClient(json.dumps(LLM_JSON))
    evaluate(
        QUESTION, "hi", METRICS, OpicLevel.IM2, OpicLevel.IM3, CONTEXT, get_settings(), client,
        model=load_catalog().get("llm", "gpt-5-nano"),
    )
    call = client.calls[0]
    assert call["model"] == "gpt-5-nano"
    assert call["reasoning_effort"] == "minimal"


def test_no_reasoning_effort_without_model() -> None:
    client = FakeClient(json.dumps(LLM_JSON))
    run(client)
    assert "reasoning_effort" not in client.calls[0]


def test_invalid_output_retried_once() -> None:
    bad = {**LLM_JSON, "scores": {**LLM_JSON["scores"], "grammar": 7}}
    client = FakeClient(json.dumps(bad), json.dumps(LLM_JSON))
    assert run(client).scores.grammar == 3
    assert len(client.calls) == 2


def test_invalid_twice_fails() -> None:
    with pytest.raises(LlmFailed):
        run(FakeClient("{}", None))


def test_api_error_fails_immediately() -> None:
    client = FakeClient(TimeoutError("slow"))
    with pytest.raises(LlmFailed):
        run(client)
    assert len(client.calls) == 1


@pytest.mark.parametrize(
    "patch",
    [
        {"strengths": []},
        {"strengths": ["a", "b", "c", "d"]},
        {"corrections": LLM_JSON["corrections"] * 4},
        {"corrections": [{**LLM_JSON["corrections"][0], "category": "spelling"}]},
        {"scores": {**LLM_JSON["scores"], "fluency": 0}},
    ],
)
def test_validation_rules(patch: dict) -> None:
    with pytest.raises(ValidationError):
        LlmEvaluation.model_validate({**LLM_JSON, **patch})
