"""llm 단계: 항목 점수·총평·교정·모범 답안 (OpenAI 구조화 출력).

등급은 입력으로만 받고 출력하지 않는다 (절대 규칙 2). 출력 스키마 원본:
specs/001-demo-grading-web/contracts/llm_output.schema.json
"""

import json
import logging
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from ai_schemas import AnalyzeContext, Metrics, OpicLevel, Question
from core.config import Settings
from core.model_catalog import ModelOption

log = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent / "prompts" / "evaluate_system.md"


class LlmScores(BaseModel):
    fluency: int = Field(ge=1, le=5)
    grammar: int = Field(ge=1, le=5)
    vocabulary: int = Field(ge=1, le=5)
    task_completion: int = Field(ge=1, le=5)


class LlmCorrection(BaseModel):
    original: str = Field(min_length=1)
    corrected: str = Field(min_length=1)
    category: Literal["grammar", "vocabulary", "expression"]
    explanation: str = Field(min_length=1)


class LlmEvaluation(BaseModel):
    scores: LlmScores
    summary: str = Field(min_length=1)
    strengths: list[str] = Field(min_length=1, max_length=3)
    weaknesses: list[str] = Field(min_length=1, max_length=3)
    corrections: list[LlmCorrection] = Field(max_length=3)
    model_answer: str = Field(min_length=1)


class LlmFailed(Exception):
    """→ ErrorCode.LLM_FAILED"""


def _obj(props: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": list(props),
        "properties": props,
    }


_STR = {"type": "string"}
_INT = {"type": "integer"}

# strict 모드 호환을 위해 개수·범위 제약은 넣지 않고 LlmEvaluation으로 검증한다
OUTPUT_SCHEMA: dict[str, Any] = _obj(
    {
        "scores": _obj(
            {"fluency": _INT, "grammar": _INT, "vocabulary": _INT, "task_completion": _INT}
        ),
        "summary": _STR,
        "strengths": {"type": "array", "items": _STR},
        "weaknesses": {"type": "array", "items": _STR},
        "corrections": {
            "type": "array",
            "items": _obj(
                {
                    "original": _STR,
                    "corrected": _STR,
                    "category": {"type": "string", "enum": ["grammar", "vocabulary", "expression"]},
                    "explanation": _STR,
                }
            ),
        },
        "model_answer": _STR,
    }
)


def build_user_message(
    question: Question,
    transcript: str,
    metrics: Metrics,
    level: OpicLevel,
    answer_level: OpicLevel,
    context: AnalyzeContext,
) -> str:
    return json.dumps(
        {
            "question": {"type": question.type.value, "text": question.text},
            "transcript": transcript,
            "metrics": metrics.model_dump(),
            "estimated_level": level.value,
            "model_answer_level": answer_level.value,
            "learner": context.model_dump(mode="json"),
        },
        ensure_ascii=False,
    )


def evaluate(
    question: Question,
    transcript: str,
    metrics: Metrics,
    level: OpicLevel,
    answer_level: OpicLevel,
    context: AnalyzeContext,
    s: Settings,
    client: Any = None,
    *,
    model: ModelOption | None = None,
) -> LlmEvaluation:
    """형식 위반이면 1회 다시 요청한다. API 오류·타임아웃은 바로 LlmFailed.
    model이 없으면 Settings.openai_feedback_model, reasoning_effort는 목록에 있을 때만 보낸다."""
    extra: dict[str, Any] = {}
    if model and model.reasoning_effort:
        extra["reasoning_effort"] = model.reasoning_effort
    if client is None:
        from openai import OpenAI

        client = OpenAI(api_key=s.openai_api_key, timeout=s.llm_timeout_sec, max_retries=0)
    messages = [
        {"role": "system", "content": PROMPT_PATH.read_text(encoding="utf-8")},
        {
            "role": "user",
            "content": build_user_message(
                question, transcript, metrics, level, answer_level, context
            ),
        },
    ]
    reason = "unknown"
    for _ in range(2):
        try:
            resp = client.chat.completions.create(
                model=model.id if model else s.openai_feedback_model,
                messages=messages,
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "evaluation", "strict": True, "schema": OUTPUT_SCHEMA},
                },
                **extra,
            )
        except Exception as e:  # openai.APIError, 타임아웃, 연결 오류
            raise LlmFailed(type(e).__name__) from e
        content = resp.choices[0].message.content
        if not content:
            reason = "empty_or_refusal"
            continue
        try:
            return LlmEvaluation.model_validate_json(content)
        except ValidationError:
            reason = "invalid_output"
            log.warning("llm output failed validation, retrying")
    raise LlmFailed(reason)
