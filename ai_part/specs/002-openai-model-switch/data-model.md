# Data Model: Azure 비활성화 + 데모 모델 전환

계약(`ai_schemas.py`)은 바뀌지 않는다. 001 [data-model](../001-demo-grading-web/data-model.md)에서 바뀌는 부분만 적는다.

## ModelOption — `core/models.yaml`

| 필드 | 타입 | 규칙 |
|---|---|---|
| id | str | OpenAI 모델 id, 종류 안에서 고유 |
| label | str | 버튼 표시명 (예: 빠름·균형·고품질) |
| description | str | 한 줄 설명 (가격대·특징) |
| kind | `stt` \| `llm` | |
| word_timestamps | bool | stt 전용, 기본 false |
| reasoning_effort | str \| None | llm 전용, 있을 때만 요청에 넣음 |

`defaults: {stt, llm}`, `fallback_stt` — 모두 목록 안의 id여야 한다(로딩 시 검증).

## SpeechTiming — `worker/metrics/timing.py`

| 필드 | 계산 |
|---|---|
| span_sec | 첫 말소리 시작 ~ 마지막 말소리 끝 |
| speech_sec | 말소리 구간 길이 합 |
| gaps_sec | 이웃한 말소리 구간 사이 침묵 길이 목록 |

출처: `timing_source=vad`(기본)면 VAD 구간, `words`면 단어 시각(단어가 없으면 VAD로 대체).

## 지표 계산 (바뀐 부분)

| 지표 | 계산 |
|---|---|
| tokens | 받아쓴 텍스트를 `[A-Za-z']+`로 나눠 소문자 |
| duration_sec | `span_sec` |
| word_count | len(tokens) |
| filler_count | tokens 중 `filler_words` |
| wpm | 필러 제외 tokens ÷ (span_sec/60) |
| pause_ratio | (span_sec − speech_sec) ÷ span_sec, [0,1] |
| long_pause_count | gaps ≥ `long_pause_sec`(2.0) |
| hesitation_count (등급용) | gaps ≥ `hesitation_gap_sec`(3.0) |
| mattr (등급용) | 필러 제외 tokens, 창 25 |
| fluency (등급용) | Azure 켜짐일 때만, 아니면 None |

`NO_SPEECH`: tokens가 없거나 말소리 구간이 없음. `AUDIO_TOO_SHORT`: span_sec < `min_speech_sec`.

## SttRaw

`{"engine": "azure" | "openai:<model>", "data": <원본>}` — Azure는 세그먼트 목록, OpenAI는 transcription 응답 dict.
기존 샘플의 `azure_raw`(세그먼트 목록)는 `{"engine": "azure", "data": azure_raw}`로 읽는다.

## ProcessingMeta (계약, 채우는 값만 변경)

- `stt_provider`: `"azure"` 또는 `"openai:<실제 쓴 모델>"` (예비로 넘어갔으면 예비 모델)
- `llm_model`: 실제 쓴 평가 모델

## 데모 결과 이벤트 (계약 밖)

`{sample, payload, grade_evidence, stt_raw, timings_ms: {convert, stt, metrics, llm}, models: {stt, llm}}`
`stt_raw`를 재사용했으면 `timings_ms.stt = 0`, `models.stt_reused = true`.
