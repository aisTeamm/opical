# Data Model: 말하기 평가 AI 서버 + 시연 데모 웹

**Feature**: [spec.md](./spec.md) | **Date**: 2026-11-08 (rev 2)

저장소는 없다. **외부 계약 모델은 모두 `ai_schemas.py`(schema_version 1)를 그대로 쓴다** — 이 파일은
백엔드와 공유하는 원본이므로 수정하지 않는다. 아래는 계약 필드를 채우는 규칙과 내부 전용 모델이다.

## 1. 계약 모델 채우는 규칙 (`ai_schemas.py`)

### Transcript / Word

| 계약 필드 | 채우는 규칙 |
|---|---|
| `Transcript.text` | Azure: 세그먼트 Display 연결 / whisper: 응답 text |
| `Word.word` | 인식 단어 |
| `Word.start`, `Word.end` | 내부 ms ÷ 1000, 소수 3자리 (초) |
| `Word.accuracy` | Azure 단어 정확도(0~100), whisper면 None |

내부 처리는 기존 `worker/metrics/types.Word`(ms 정수)를 쓰고, 계약 변환은 마지막에 한 번만 한다.

### Metrics (계약 지표)

| 필드 | 계산 | 설정 |
|---|---|---|
| `duration_sec` | 첫 단어 start ~ 마지막 단어 end (초, 소수 2자리) | |
| `word_count` | 인식된 전체 단어 수 (필러 포함) | |
| `wpm` | 필러 제외 단어 수 ÷ (duration_sec/60), 소수 2자리. duration 0이면 0 | `filler_words` |
| `pause_ratio` | (duration_sec − Σ단어 길이) ÷ duration_sec, [0,1]로 자름. duration 0이면 0 | |
| `long_pause_count` | 연속 단어 공백 ≥ `long_pause_sec` 횟수 | `long_pause_sec = 2.0` |
| `filler_count` | 단어(소문자·구두점 제거)가 `filler_words`에 있는 개수 | `filler_words = [um, uh, er, ah, erm, hmm]` |

### Pronunciation

`accuracy`, `fluency`, `prosody` = Azure 세그먼트 점수의 단어 수 가중 평균(소수 1자리). whisper면 객체 전체 None.

### Evaluation

| 필드 | 출처 |
|---|---|
| `estimated_level` | **규칙 등급**(§2.2). 언어 모델 아님 |
| `scores.{fluency,grammar,vocabulary,task_completion}` | 언어 모델 (1~5 정수) |
| `summary`, `strengths`, `weaknesses` | 언어 모델 (한국어) |

### Correction / ModelAnswer

- `Correction` 0~3개: 언어 모델. `category ∈ {grammar, vocabulary, expression}`, `explanation` 한국어.
- `ModelAnswer.level`: 코드가 정함 — `context.target_level`이 있으면 그것, 없으면 `estimated_level`의
  한 단계 위(최대 `AL`). `ModelAnswer.text`: 언어 모델이 그 수준으로 작성한 영어 답안.

### CallbackPayload 상태 규칙

```
요청 음성 없음                 → failed AUDIO_NOT_FOUND   (retryable=false)
디코딩·변환 실패               → failed UNSUPPORTED_FORMAT (false)
Azure·whisper 모두 실패        → failed STT_FAILED        (true)
인식 단어 0개                  → failed NO_SPEECH         (false)
duration_sec < min_speech_sec  → failed AUDIO_TOO_SHORT   (false)
언어 모델 실패·형식 위반       → failed LLM_FAILED        (true)
전체 analysis_timeout_sec 초과 → failed TIMEOUT           (true)
그 밖의 예외                   → failed INTERNAL          (true)
그 외                          → done (whisper 사용 시 pronunciation=None)
```

`AnalyzeError.message`에는 키·음성·받아쓴 텍스트를 넣지 않는다.
`ProcessingMeta.stt_provider ∈ {"azure", "whisper", None}`, `llm_model` = 설정의 모델명(호출했을 때만).

## 2. 내부 모델 (계약 밖, 결과에 싣지 않음)

### 2.1 GradeFeatures — 등급 규칙 입력

| 필드 | 계산 | 설정 |
|---|---|---|
| wpm | 계약 `wpm`과 같음 | |
| filler_per_min | filler_count ÷ (duration_sec/60) | |
| hesitation_count | 공백 ≥ `hesitation_gap_sec` 횟수 | `hesitation_gap_sec = 3.0` (opical) |
| mattr | 창 `mattr_window`(25) 이동 평균 TTR, 단어 수 < 창이면 전체 TTR. 필러 제외, 소문자 | `mattr_window = 25` |
| fluency | `Pronunciation.fluency` 또는 None | |
| duration_sec | 계약과 같음 | |

### 2.2 GradePrediction

| 필드 | 규칙 |
|---|---|
| level | `OpicLevel` 중 `IM1`~`AL`, 미달이면 `IL` |
| predictor | `"rule_v1"` |
| evidence | 판정된 등급(미달이면 IM1) 기준별 `{metric, actual, threshold, op, passed}`; `passed=None`은 판정 불가로 비율 계산에서 제외 |

알고리즘: `grade_rules.yaml`의 등급을 높은 순(AL→IM1)으로 보며, 판정 가능한 기준 중 충족 비율 ≥
`pass_ratio`(0.7)인 첫 등급. evidence는 데모 화면과 CLI에서만 쓴다.

### 2.3 LlmEvaluation — 언어 모델 구조화 출력

[contracts/llm_output.schema.json](./contracts/llm_output.schema.json). 등급 필드는 의도적으로 없다.
`scores`, `summary`, `strengths`(1~3), `weaknesses`(1~3), `corrections`(0~3), `model_answer`(영어 문자열).

## 3. 데모 전용

### DemoQuestion — `demo/questions.json`

계약 `Question`과 같은 형태 `{id, text, type}`. `q1`~`q5`, type은
`self_intro`, `description`, `past_experience`, `roleplay_ask`, `comparison`.

### DemoSample — `demo/samples/<id>.json` + `<id>.wav`

`{id, label, question_id, payload: CallbackPayload, grade_evidence, azure_raw}`.
웹 응답에서는 `azure_raw`를 뺀다. `azure_raw`는 STT 없이 재계산(`--from-raw`)할 때 쓴다.

### 분석 단계 (데모 SSE stage 순서)

`convert` → `stt` → `metrics` → `llm` → `result`
