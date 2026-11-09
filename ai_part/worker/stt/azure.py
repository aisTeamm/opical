"""Azure Speech SDK 연속 인식 + 자유 발화 발음 평가 (PRD F07).

구현 브랜치: feature/ai-*-azure-continuous
"""

import json
import threading
from dataclasses import dataclass
from typing import Any

from worker.metrics.types import Word

TICKS_PER_MS = 10_000  # Azure Offset/Duration 단위는 100ns
SCORE_KEYS = ("AccuracyScore", "FluencyScore", "CompletenessScore", "ProsodyScore", "PronScore")


class AzureSttError(RuntimeError):
    """Azure 인식 실패 — 호출 측에서 OpenAI 받아쓰기로 넘긴다."""


@dataclass(frozen=True, slots=True)
class SttResult:
    text: str
    words: list[Word]
    scores: dict[str, float]  # 발음 평가 점수 (단어 수 가중 평균, 0~100)
    raw: list[dict[str, Any]]  # 원본 응답 — stt_raw로 재분석 시 재사용 (절대 규칙 6)
    engine: str = "azure"  # azure | openai:<model> (ProcessingMeta.stt_provider)


def parse_segments(raw: list[dict[str, Any]]) -> SttResult:
    """Azure Detailed JSON 세그먼트 목록 → SttResult. I/O 없는 순수 함수."""
    texts: list[str] = []
    words: list[Word] = []
    weighted: dict[str, float] = {}
    weights: dict[str, int] = {}
    for seg in raw:
        nbest = (seg.get("NBest") or [{}])[0]
        if display := nbest.get("Display", seg.get("DisplayText", "")):
            texts.append(display)
        seg_words = nbest.get("Words", [])
        for w in seg_words:
            start = w["Offset"] // TICKS_PER_MS
            words.append(
                Word(
                    w=w["Word"],
                    start_ms=start,
                    end_ms=start + w["Duration"] // TICKS_PER_MS,
                    accuracy=w.get("PronunciationAssessment", {}).get("AccuracyScore"),
                )
            )
        pa = nbest.get("PronunciationAssessment", {})
        n = max(len(seg_words), 1)
        for k in SCORE_KEYS:
            if k in pa:
                weighted[k] = weighted.get(k, 0.0) + pa[k] * n
                weights[k] = weights.get(k, 0) + n
    scores = {k: round(weighted[k] / weights[k], 1) for k in weighted}
    return SttResult(text=" ".join(texts), words=words, scores=scores, raw=raw)


def recognize(
    wav_path: str, key: str, region: str, language: str, timeout_sec: float = 300
) -> SttResult:
    """16kHz 모노 WAV 파일을 연속 인식한다. 실패하면 AzureSttError."""
    import azure.cognitiveservices.speech as speechsdk  # worker extra 전용

    speech_config = speechsdk.SpeechConfig(subscription=key, region=region)
    speech_config.speech_recognition_language = language
    speech_config.output_format = speechsdk.OutputFormat.Detailed
    speech_config.request_word_level_timestamps()

    # 자유 발화: reference_text 없이 평가 (miscue는 기준 문장이 있어야 의미가 있음)
    pa_config = speechsdk.PronunciationAssessmentConfig(
        reference_text="",
        grading_system=speechsdk.PronunciationAssessmentGradingSystem.HundredMark,
        granularity=speechsdk.PronunciationAssessmentGranularity.Word,
        enable_miscue=False,
    )
    pa_config.enable_prosody_assessment()

    recognizer = speechsdk.SpeechRecognizer(
        speech_config=speech_config,
        audio_config=speechsdk.audio.AudioConfig(filename=wav_path),
    )
    pa_config.apply_to(recognizer)

    raw: list[dict[str, Any]] = []
    errors: list[str] = []
    done = threading.Event()

    def on_recognized(evt: Any) -> None:
        if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
            prop = speechsdk.PropertyId.SpeechServiceResponse_JsonResult
            raw.append(json.loads(evt.result.properties.get(prop)))

    def on_canceled(evt: Any) -> None:
        details = evt.cancellation_details
        if details.reason == speechsdk.CancellationReason.Error:
            errors.append(f"{details.error_code}: {details.error_details}")
        done.set()

    recognizer.recognized.connect(on_recognized)
    recognizer.canceled.connect(on_canceled)
    recognizer.session_stopped.connect(lambda _evt: done.set())

    recognizer.start_continuous_recognition()
    finished = done.wait(timeout_sec)
    recognizer.stop_continuous_recognition()

    if errors:
        raise AzureSttError(errors[0])
    if not finished:
        raise AzureSttError(f"timeout after {timeout_sec}s")
    return parse_segments(raw)
