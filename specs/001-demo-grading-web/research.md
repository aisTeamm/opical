# Research: 말하기 평가 시연 데모 웹

**Feature**: [spec.md](./spec.md) | **Date**: 2026-11-08

Technical Context의 미확정 항목과 외부 의존성별 조사 결과. 모든 결정은 사용자 지시에 따라 권장안을 채택했다.

## R1. 브라우저 녹음 형식

- **Decision**: `AudioContext({ sampleRate: 16000 })` + AudioWorklet으로 마이크 PCM을 받아
  클라이언트에서 16kHz 모노 16bit WAV로 인코딩해 업로드한다.
- **Rationale**: Chrome·Edge의 MediaRecorder 기본 출력은 webm/opus라 서버 변환(ffmpeg)이 필요하다.
  클라이언트에서 WAV를 만들면 녹음 경로는 ffmpeg 없이 동작해 시연 장비 의존성이 줄어든다.
  Azure STT 권장 입력(16kHz 모노 PCM)과도 바로 맞는다.
- **Alternatives**: MediaRecorder(webm) + 서버 ffmpeg 변환 — 업로드 경로와 코드를 공유하지만
  녹음 경로까지 ffmpeg에 의존하게 되어 기각. ScriptProcessorNode — 폐기 예정 API라 AudioWorklet 우선,
  미지원 브라우저 대비 폴백으로만 둔다.

## R2. 업로드 파일 변환

- **Decision**: 업로드 파일이 16kHz 모노 PCM WAV가 아니면 ffmpeg로 변환한다
  (`-ac 1 -ar 16000 -sample_fmt s16`). 이미 맞는 WAV는 그대로 쓴다. 시연 PC에는 ffmpeg를 설치한다
  (`winget install Gyan.FFmpeg`).
- **Rationale**: opical 워커 convert 단계와 같은 방식이라 이식 시 그대로 쓸 수 있다.
- **Alternatives**: pydub/av 라이브러리 — 결국 ffmpeg 바이너리가 필요하거나 의존성이 커져 기각.

## R3. Azure 발음 평가 (주 STT)

- **Decision**: 기존 `worker/stt/azure.py`를 그대로 쓴다 — 연속 인식, `reference_text=""`(자유 발화),
  HundredMark, 단어 단위, 운율 평가 사용, 언어 `en-US`.
- **Findings**: 참조 문장을 빼면 unscripted(자유 발화) 평가로 동작한다. 운율 평가는 en-US 전용이며
  SDK 1.35 이상이 필요하다(opical 의존성 `>=1.45` 충족). 자유 발화 평가는 요금이 scripted와 다르다.
- **Open risk**: `koreacentral` 리전의 발음 평가 지원 여부를 조사로 확정하지 못했다.
  → 첫 작업(스파이크)에서 실제 호출로 확인하고, 미지원이면 지원 리전(예: `eastus`, `southeastasia`)에
  Speech 리소스를 만든다. 리전은 설정값이라 코드 변경은 없다.

## R4. 필러(um, uh) 인식

- **Decision**: 필러 수는 STT 단어 목록에서 설정된 필러 목록(`Settings.filler_words`)과 일치하는
  단어를 세서 계산한다. 스파이크에서 Azure가 필러를 남기는지 확인하고, 지워지면 Azure의 disfluency 제거
  (TrueText 후처리) 비활성화 옵션을 시험한다. 그래도 지워지면 데모에서는 분당 필러 수를 "참고값"으로
  표시하고, 등급 판정에서 해당 기준을 빼는 대신 그대로 두되 리허설로 영향 범위를 확인한다.
- **Findings**: Azure en-US는 기본적으로 "uh", "uhmm" 같은 필러를 표시 텍스트에서 제거한다.
  TrueText 설정으로 끄면 필러가 남는다는 답변이 있으나 공식 문서화가 약하다. 빠른 발화에서는 필러가
  누락될 수 있다.
- **Alternatives**: 단어 사이 짧은 무음 구간을 필러로 추정(`filler_like_gap_sec`) — 오탐이 많아 보조
  지표로만 검토. whisper — 역시 필러를 지우는 경향이 있어 대안이 아니다.

## R5. 예비 STT (whisper-1)

- **Decision**: Azure가 실패(취소·오류·시간 초과)하면 OpenAI `whisper-1`을
  `response_format="verbose_json"`, `timestamp_granularities=["word"]`로 호출해 단어 시각을 얻는다.
  발음 점수는 없음 → 상태 `partial`.
- **Rationale**: opical PRD F07에 정해진 예비 경로이고, 단어 시각이 있어야 지표를 계산할 수 있다.
- **Alternatives**: 예비 없이 실패 처리 — 시연 중단 위험이 커 기각.

## R6. LLM 평가와 구조화 출력

- **Decision**: OpenAI API의 JSON Schema 구조화 출력(strict)으로 피드백을 받는다. 모델명은
  `Settings.openai_feedback_model`(기본 `gpt-5-mini`)로 두고 시연 전 실제 사용 가능 여부를 확인한다.
  입력: 질문, 받아쓴 텍스트, 말하기 지표, 계산된 예상 등급. 출력 스키마는
  [contracts/llm_output.schema.json](./contracts/llm_output.schema.json).
- **Findings**: `gpt-5-mini`는 2025년 8월 GPT-5와 함께 나온 경량 모델로 확인되나, 2026-11 기준 최신
  모델 목록은 공식 문서로 확인하지 못했다. 이후 모델은 reasoning 기본값이 다르다는 보고가 있어
  추론 강도는 설정하지 않고 모델 기본값을 쓴다.
- **Rationale**: 구조화 출력은 파싱 실패를 없애 FR-012 부분 실패 처리를 단순하게 한다.
  모델을 설정으로 빼면 비용·품질에 맞춰 바꿀 수 있다.
- **Alternatives**: 자유 텍스트 + 후처리 파싱 — 시연 중 형식 깨짐 위험으로 기각.
  LLM에 음성을 직접 입력 — 등급 결정성(원칙 I)과 무관하지만 비용·지연이 커 기각.

## R7. 규칙 기반 등급 계산 (rule_v1)

- **Decision**: opical `core/grading/grade_rules.yaml`을 복사해 쓴다. 높은 등급(AL)부터 내려가며
  해당 등급 기준 중 "판정 가능한 기준" 대비 충족 비율이 `pass_ratio`(0.7) 이상인 첫 등급을 고른다.
  어느 등급도 못 넘으면 `below_IM1`("IL 이하"). 발음 유창성 점수가 없으면 `fluency_min` 기준은
  판정 불가로 빼고 계산한다(Clarification Q1). 등급별 각 기준의 충족 여부를 근거로 함께 돌려준다.
- **Rationale**: 원칙 I(결정적 판정)·II(문법 제외)를 지키고, 근거 표시(FR-010)를 바로 만들 수 있다.

## R8. 진행 단계 표시

- **Decision**: `POST /api/analyze` 응답을 `text/event-stream`(SSE 형식)으로 스트리밍한다. 브라우저는
  `fetch` + `ReadableStream`으로 읽는다(EventSource는 POST·파일 업로드를 못 함).
  이벤트: `stage`(convert/stt/metrics/grade/llm) → `result` 또는 `error`.
- **Rationale**: 요청 하나로 업로드와 진행 표시를 모두 처리하고, 작업 ID·저장소가 필요 없다(저장 없음 요구).
- **Alternatives**: 작업 ID + 폴링 — 메모리 상태 관리가 필요해 기각. WebSocket — 과함.

## R9. 무음·짧은 답변 판정

- **Decision**: 클라이언트는 녹음 길이가 10초 미만이면 업로드 전에 막는다. 서버는 STT 결과의 말한 시간
  (첫 단어 시작~마지막 단어 끝)이 `Settings.min_speech_sec`(10초) 미만이면 `failed`(사유 `too_short`,
  단어 0개면 `silent`)로 돌려준다.
- **Rationale**: 별도 VAD 라이브러리 없이 STT 단어 시각으로 충분하다. 사유 값은 opical `RetryReason`과 같다.
- **Alternatives**: webrtcvad·silero VAD — 데모 범위에서 의존성 대비 이득이 적어 보류(opical VAD 단계에서 재검토).

## R10. 샘플 결과

- **Decision**: `scripts/analyze_file.py`로 준비 녹음 3개를 분석해 `demo/samples/<id>.json`
  (분석 결과 + `azure_raw`)과 `<id>.wav`로 저장한다. `--from-raw` 옵션으로 STT 재호출 없이
  지표·등급만 다시 계산할 수 있다(원칙 III). 데모 서버는 샘플 JSON을 그대로 응답한다.
- **Rationale**: 네트워크 없이 즉시 표시(SC-002), 기준값 보정 시 STT 비용 없이 재계산.

## R12. `ai_schemas.py` 계약 반영 (rev 2)

- **Decision**: `ai_schemas.py`를 수정하지 않고 저장소 루트에서 그대로 import 한다. AI 서버
  (`POST /ai/analyze` → 202 → 콜백)를 `server/`에, 데모를 같은 FastAPI 앱의 `/demo`에 둔다.
  분석 코어(`worker/analysis.py`)는 `CallbackPayload`를 돌려주고 서버·데모·CLI가 공유한다.
- **Rationale**: 계약 파일은 백엔드와 같은 원본을 유지해야 한다. 코어를 하나로 두면 데모에서 검증한 결과가
  곧 백엔드가 받을 결과다.
- **Contract gaps → 결정**: 부분 상태 없음 → whisper는 `done`(pronunciation None), LLM 실패는
  `failed/LLM_FAILED`. 등급 미달 표현 없음 → `IL`. 계약 지표와 rule_v1 입력이 달라 내부 `GradeFeatures`를
  따로 계산. 콜백 인증 필드 없음 → `X-AI-Callback-Token` 헤더(설정값).
- **opical과의 관계**: opical 워커는 SQS→Lambda 구조이고 이 계약은 HTTP AI 서버 구조다. 분석 코어
  (`worker/`, `core/`)는 두 구조 모두에서 재사용할 수 있게 입출력을 계약 모델로만 둔다. 어느 구조로
  배포할지는 팀 결정 사항으로 남긴다.

## R11. 의존성

- **Decision**: 기존 의존성에 `fastapi`, `uvicorn[standard]`, `python-multipart`, `pyyaml`을 추가하고
  dev에 `httpx`(TestClient)를 추가한다. 버전 범위는 opical과 맞춘다. `python-multipart`는 데모 전용
  (opical API는 업로드를 S3 presigned URL로 처리).
