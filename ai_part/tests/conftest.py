import wave
from pathlib import Path

import numpy as np
import pytest

from ai_schemas import AnalyzeContext, Question, QuestionType
from worker.llm.evaluate import LlmEvaluation
from worker.stt.azure import SttResult

QUESTION = Question(
    id="q3", text="Tell me about a memorable trip.", type=QuestionType.past_experience
)
CONTEXT = AnalyzeContext(self_level=3)
RATE = 16000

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

# 받아쓴 텍스트: 41단어(12×3 + 5), 그중 필러 um 3개
TRANSCRIPT = (
    "I went to Jeju with my family and we ate fish um "
    "I went to Jeju with my family and we ate fish um "
    "I went to Jeju with my family and we ate fish um "
    "I went to Jeju with"
)


# ---------- 합성 음성 ----------


def synth(*parts: tuple[str, float]) -> np.ndarray:
    """("s", 초) = 말소리(220Hz 사인), ("_", 초) = 조용한 잡음(-80dBFS)."""
    rng = np.random.default_rng(0)
    out = []
    for kind, sec in parts:
        n = int(RATE * sec)
        if kind == "s":
            out.append(0.3 * np.sin(2 * np.pi * 220 * np.arange(n) / RATE))
        else:
            out.append(rng.normal(0, 1e-4, n))
    return np.concatenate(out).astype(np.float32)


def write_wav(path: Path, samples: np.ndarray) -> Path:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return path


# 앞 0.5초 무음 → 말 1초·쉼 0.5초 ×10 → 쉼 3.2초 → 말 1초·쉼 0.5초 ×9 → 말 1초 → 뒤 0.5초 무음
# 말소리 구간 20개, 침묵: 0.5초 18개 + 3.2초 1개, 답변 길이 = 20 + 0.5*18 + 3.2 = 32.2초
SPEECH_PARTS: list[tuple[str, float]] = [
    ("_", 0.5),
    *[p for _ in range(10) for p in (("s", 1.0), ("_", 0.5))][:-1],
    ("_", 3.2),
    *[p for _ in range(10) for p in (("s", 1.0), ("_", 0.5))][:-1],
    ("_", 0.5),
]


@pytest.fixture
def wav_file(tmp_path: Path) -> Path:
    return write_wav(tmp_path / "answer.wav", synth(*SPEECH_PARTS))


@pytest.fixture
def silent_wav(tmp_path: Path) -> Path:
    return write_wav(tmp_path / "silent.wav", synth(("_", 5.0)))


@pytest.fixture
def short_wav(tmp_path: Path) -> Path:
    return write_wav(tmp_path / "short.wav", synth(("_", 0.5), ("s", 4.0), ("_", 0.5)))


# ---------- 가짜 STT·LLM ----------


def openai_result(model: str = "gpt-4o-mini-transcribe", text: str = TRANSCRIPT) -> SttResult:
    return SttResult(
        text=text, words=[], scores={}, raw=[{"text": text}], engine=f"openai:{model}"
    )


def azure_result(text: str = TRANSCRIPT) -> SttResult:
    return SttResult(
        text=text,
        words=[],
        scores={
            "AccuracyScore": 88.0, "FluencyScore": 75.0, "ProsodyScore": 70.0, "PronScore": 80.0
        },
        raw=[{"seg": 1}],
    )


@pytest.fixture
def llm_ok():
    return lambda *args, **kw: LlmEvaluation.model_validate(LLM_JSON)
