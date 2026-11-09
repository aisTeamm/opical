# API Contract: AI 서버 + 데모

모델 정의는 `ai_schemas.py`(schema_version 1), 채우는 규칙은 [data-model.md](../data-model.md).
외부 서비스 키·콜백 토큰은 어떤 응답에도 포함되지 않는다 (FR-017).

## A. AI 서버 (백엔드 → AI)

### POST /ai/analyze

- Body: `AnalyzeRequest`
- `202` → `AnalyzeAccepted` (`{"job_id": "...", "accepted": true}`)
- 같은 `(job_id, attempt)`가 진행 중이면 다시 분석하지 않고 `202` 같은 응답 (멱등)
- 본문 검증 실패 → `422` (FastAPI 기본)

처리: 백그라운드에서 S3(`audio.bucket`, `audio.key`)를 임시 파일로 받음 → 분석 → 콜백 → 임시 파일 삭제.

### 콜백: POST {callback_url}

- Body: `CallbackPayload` (`done` + `result` 또는 `failed` + `error`, `meta` 필수)
- Header: `X-AI-Callback-Token: <Settings.callback_token>` (설정이 비어 있으면 생략)
- 2xx가 아니거나 연결 실패 → 1s, 2s, 4s 간격으로 최대 3번 재시도. 그래도 실패하면 로그만 남김
  (job_id·attempt·상태 코드만, 본문 없음)

### GET /health

`200 {"status": "ok"}`

## B. 데모 (브라우저 → 데모 서버, 시연 전용)

같은 프로세스에서 `/demo` 아래로 제공한다. 정적 화면: `GET /` → `demo/static/index.html`.

### GET /demo/api/questions

`200` `Question[]` (5개)

### GET /demo/api/samples

`200 [{ "id": "sample_ih", "label": "강한 답변", "question_id": "q3", "level": "IH" }]`

### GET /demo/api/samples/{id}

`200 { "sample": true, "payload": CallbackPayload, "grade_evidence": [...] }` / `404`

### GET /demo/samples/{id}.wav

샘플 음성.

### POST /demo/api/analyze

`multipart/form-data`: `question_id`(q1~q5), `audio`(webm, mp4, m4a, wav / 최대 20MB)

- 검증 실패 → `400 {"detail": "unsupported_format" | "file_too_large" | "unknown_question"}`
- 통과 → `200 text/event-stream`

```
event: stage
data: {"stage": "convert"}        # 이어서 stt, metrics, llm

event: result
data: {"sample": false, "payload": <CallbackPayload>, "grade_evidence": [...]}
```

- 실패도 `result` 이벤트의 `payload.status = "failed"`로 보낸다.
- 데모 요청의 `context`는 고정값 `{self_level: 3}`, `job_id`는 `demo-<uuid>`.
