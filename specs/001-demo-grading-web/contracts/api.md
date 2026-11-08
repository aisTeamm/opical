# API Contract: 데모 서버

Base URL: `http://localhost:8000` (로컬 시연 전용, 인증 없음). 필드 정의는 [data-model.md](../data-model.md).
외부 서비스 키는 어떤 응답에도 포함되지 않는다 (FR-017).

## GET /api/questions

시연 질문 5개.

```json
200 [{ "id": "q1", "type": "self_intro", "text": "Let's start the interview. Tell me a little about yourself." }]
```

## GET /api/samples

샘플 목록 (결과 본문 제외).

```json
200 [{ "id": "sample_ih", "label": "강한 답변", "question_id": "q3", "grade": "IH" }]
```

## GET /api/samples/{id}

```
200 AnalysisResult (is_sample=true, azure_raw 제외)
404 { "detail": "sample not found" }
```

## GET /samples/{id}.wav

샘플 음성 (정적 파일).

## POST /api/analyze

`multipart/form-data`

| 필드 | 필수 | 규칙 |
|---|---|---|
| question_id | O | `q1`~`q5` |
| audio | O | wav, m4a, mp3, webm / 최대 20MB |

요청 검증 실패는 스트림 전에 일반 응답으로 돌려준다.

```
400 { "detail": "unsupported_format" | "file_too_large" | "unknown_question" }
```

검증 통과 시 `200 Content-Type: text/event-stream`. 이벤트 형식:

```
event: stage
data: {"stage": "convert"}

event: stage
data: {"stage": "stt"}

event: stage
data: {"stage": "metrics"}

event: stage
data: {"stage": "grade"}

event: stage
data: {"stage": "llm"}

event: result
data: <AnalysisResult JSON>
```

- `failed`도 `result` 이벤트로 보낸다 (`status: "failed"`, `failure_reason` 포함).
- 예상하지 못한 서버 오류만 `event: error`, `data: {"message": "..."}`로 보내고 스트림을 닫는다.
  메시지에 키·음성·텍스트 내용을 넣지 않는다.
- 전체 분석은 `Settings.analysis_timeout_sec`(60초)를 넘기면 `failed`/`timeout`.

### AnalysisResult 예 (partial: LLM 실패)

```json
{
  "status": "partial",
  "question_id": "q3",
  "transcript": { "text": "Last summer I went to Jeju...", "engine": "azure",
                  "words": [{ "w": "last", "start_ms": 320, "end_ms": 610, "accuracy": 96.0 }] },
  "pronunciation": { "accuracy": 88.2, "fluency": 74.5, "prosody": 70.1, "overall": 78.9 },
  "metrics": { "duration_sec": 62.4, "wpm": 104.3, "filler_per_min": 2.9,
               "hesitation_count": 1, "mattr": 0.69 },
  "grade": { "grade": "IM3", "predictor": "rule_v1",
             "evidence": [{ "metric": "wpm", "actual": 104.3, "threshold": 100, "op": "min", "passed": true }] },
  "feedback": null,
  "partial_reasons": ["llm_failed"],
  "failure_reason": null,
  "is_sample": false,
  "timings_ms": { "convert": 40, "stt": 9800, "metrics": 2, "grade": 1, "llm": 15000 }
}
```
