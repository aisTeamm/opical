import wave
from pathlib import Path

import pytest

from ai_schemas import AnalyzeContext, Question, QuestionType
from worker.llm.evaluate import LlmEvaluation
from worker.metrics.types import Word
from worker.stt.azure import SttResult

QUESTION = Question(
    id="q3", text="Tell me about a memorable trip.", type=QuestionType.past_experience
)
CONTEXT = AnalyzeContext(self_level=3)

LLM_JSON = {
    "scores": {"fluency": 3, "grammar": 3, "vocabulary": 4, "task_completion": 4},
    "summary": "전반적으로 잘 말했어요. 시제를 더 정확히 쓰면 좋아요.",
    "strengths": ["경험을 순서대로 설명했어요."],
    "weaknesses": ["과거 시제를 섞어 썼어요."],
    "corrections": [
        {
            "original": "I go to Jeju last year",
            "corrected": "I went to Jeju last year",
            "category": "grammar",
            "explanation": "과거 일이므로 과거형을 써요.",
        }
    ],
    "model_answer": "Last summer, I went to Jeju Island with my family...",
}


def make_words(n: int = 40, step_ms: int = 500) -> list[Word]:
    """n개 단어, 0.5초 간격 (n=40 → 약 20초 발화)."""
    vocab = ["i", "went", "to", "jeju", "with", "my", "family", "and", "we", "ate", "fish", "um"]
    return [
        Word(vocab[i % len(vocab)], i * step_ms, i * step_ms + 400, accuracy=90.0) for i in range(n)
    ]


def azure_result(words: list[Word] | None = None) -> SttResult:
    return SttResult(
        text="I went to Jeju with my family.",
        words=make_words() if words is None else words,
        scores={
            "AccuracyScore": 88.0, "FluencyScore": 75.0, "ProsodyScore": 70.0, "PronScore": 80.0
        },
        raw=[{"seg": 1}],
    )


@pytest.fixture
def wav_file(tmp_path: Path) -> Path:
    p = tmp_path / "answer.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * 16000)
    return p


@pytest.fixture
def llm_ok():
    return lambda *args: LlmEvaluation.model_validate(LLM_JSON)
