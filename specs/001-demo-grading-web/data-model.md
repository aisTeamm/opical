# Data Model: 말하기 평가 시연 데모 웹

**Feature**: [spec.md](./spec.md) | **Date**: 2026-11-08

저장소는 없다. 아래는 메모리 안 객체와 API 응답(JSON) 형태다. 응답 전체 스키마는
[contracts/api.md](./contracts/api.md) 참고.

## DemoQuestion (시연 질문)

| 필드 | 타입 | 규칙 |
|---|---|---|
| id | str | `q1`~`q5`, 고유 |
| type | QuestionType | `self_intro`, `description`, `past_experience`, `roleplay_ask`, `comparison` — 5개가 서로 다름 |
| text | str | 영어 질문 문장 |

출처: `demo/questions.json` (고정 5개, 런타임 변경 없음).

## Word (단어 시각) — 기존 `worker/metrics/types.py`

| 필드 | 타입 | 규칙 |
|---|---|---|
| w | str | 인식된 단어 |
| start_ms / end_ms | int | `0 <= start_ms <= end_ms` |
| accuracy | float \| None | 0~100, 예비 STT면 None |

## Transcript (받아쓰기 결과)

| 필드 | 타입 | 규칙 |
|---|---|---|
| text | str | 표시용 전체 텍스트 |
| words | list[Word] | 시작 시각 오름차순 |
| engine | SttEngine | `azure` \| `whisper` |
| azure_raw | list[dict] \| None | Azure 원본 세그먼트. 샘플 JSON에만 보존, 웹 응답에는 넣지 않음 |

## PronunciationScores (발음 평가) — engine이 `azure`일 때만

| 필드 | 타입 | 규칙 |
|---|---|---|
| accuracy, fluency, prosody, overall | float | 0~100, 소수 1자리. 세그먼트별 단어 수 가중 평균 |

## SpeechMetrics (말하기 지표)

| 필드 | 타입 | 계산 |
|---|---|---|
| duration_sec | float | 첫 단어 start ~ 마지막 단어 end |
| wpm | float | 필러 제외 단어 수 ÷ (duration_sec/60) |
| filler_per_min | float | 필러 수 ÷ (duration_sec/60) |
| hesitation_count | int | 연속 단어 공백 ≥ `hesitation_gap_sec`(3.0) 횟수 |
| mattr | float | 창 크기 `mattr_window`(25) 이동 평균 TTR. 단어 수 < 창이면 전체 TTR |

검증: duration_sec가 0이면 wpm·filler_per_min = 0.

## GradePrediction (예상 등급)

| 필드 | 타입 | 규칙 |
|---|---|---|
| grade | str | `IM1`,`IM2`,`IM3`,`IH`,`AL` 또는 `below_IM1` |
| predictor | str | `rule_v1` |
| evidence | list[GradeEvidence] | 판정된 등급(미달이면 IM1)의 기준별 충족 여부 |

GradeEvidence: `metric`(wpm 등), `actual`(float\|None), `threshold`(float), `op`(`min`\|`max`),
`passed`(bool\|None — None이면 판정 불가로 비율 계산에서 제외).

## LanguageFeedback (언어 평가) — 계약: [feedback.schema.json](./contracts/feedback.schema.json)

| 필드 | 타입 | 규칙 |
|---|---|---|
| scores | {task, organization, vocabulary, grammar} | 각 1~5 정수, 등급 미반영 참고 점수 |
| strengths | list[str] | 2~3개, 한국어 |
| improvements | list[str] | 2~3개, 한국어 |
| corrections | list[{original, corrected, reason}] | 0~3개, original/corrected는 영어 |
| next_practice | str | 1개, 한국어 |

## AnalysisResult (분석 결과)

| 필드 | 타입 | 규칙 |
|---|---|---|
| status | JobStatus | `succeeded` \| `partial` \| `failed` (웹 데모는 이 3개만 사용) |
| question_id | str | |
| transcript | Transcript \| None | failed면 None 가능 |
| pronunciation | PronunciationScores \| None | whisper면 None |
| metrics | SpeechMetrics \| None | |
| grade | GradePrediction \| None | |
| feedback | LanguageFeedback \| None | LLM 실패 시 None |
| partial_reasons | list[str] | `stt_fallback`, `llm_failed` |
| failure_reason | str \| None | `too_short`, `silent`, `stt_failed`, `timeout`, `invalid_audio` |
| is_sample | bool | 샘플 결과면 true |
| timings_ms | dict[str,int] | 단계별 소요 시간 (로그·리허설용) |

### 상태 결정 규칙

```
STT 둘 다 실패 / 무음 / 10초 미만 / 시간 초과 → failed
그 외:
  partial_reasons = []
  engine == whisper → + stt_fallback
  feedback 없음     → + llm_failed
  status = partial if partial_reasons else succeeded
```

## 분석 단계 (SSE stage 이벤트 순서)

`convert` → `stt` → `metrics` → `grade` → `llm` → (`result` | `error`)

각 단계는 같은 입력이면 같은 결과(멱등). `llm`을 제외한 단계는 결정적이다.
