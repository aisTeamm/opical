# API Contract 변경: 데모 모델 전환

001 [contracts/api.md](../../001-demo-grading-web/contracts/api.md)에 추가·변경되는 것만 적는다. AI 서버(`/ai/analyze`)는 변경 없음.

## GET /demo/api/models (신규)

```json
200 {
  "verified": true,
  "pronunciation_enabled": false,
  "defaults": { "stt": "gpt-4o-mini-transcribe", "llm": "gpt-5-mini" },
  "stt": [
    { "id": "gpt-4o-mini-transcribe", "label": "빠름", "description": "...", "available": true, "word_timestamps": false }
  ],
  "llm": [
    { "id": "gpt-5-mini", "label": "균형", "description": "...", "available": true }
  ]
}
```

- `verified=false`면 OpenAI 모델 목록 조회 실패 → 모든 `available`은 `null`(확인 안 됨).

## POST /demo/api/analyze (필드 추가)

| 필드 | 필수 | 규칙 |
|---|---|---|
| question_id | O | 기존 |
| audio | O | 기존 |
| stt_model | X | 목록의 stt id. 없으면 기본값 |
| llm_model | X | 목록의 llm id. 없으면 기본값 |
| stt_raw | X | JSON 문자열, 최대 900KB, `{"engine", "data"}`. 있으면 받아쓰기 생략 |

추가 400 detail: `unknown_model`, `invalid_stt_raw`.

`result` 이벤트 데이터:

```json
{
  "sample": false,
  "payload": { "...": "CallbackPayload" },
  "grade_evidence": [],
  "stt_raw": { "engine": "openai:gpt-4o-mini-transcribe", "data": {} },
  "models": { "stt": "openai:gpt-4o-mini-transcribe", "llm": "gpt-5-mini", "stt_reused": false },
  "timings_ms": { "convert": 40, "stt": 2100, "metrics": 15, "llm": 6200 }
}
```

`stt_raw`를 재사용하면 `stage` 이벤트 `stt`에 `{"stage": "stt", "reused": true}`.

## GET /demo/api/samples/{id} (필드 추가)

응답에 `stt_raw`를 포함한다(다시 평가용). 기존 `azure_raw`만 있는 샘플은 `{"engine": "azure", "data": ...}`로 변환해 준다.
