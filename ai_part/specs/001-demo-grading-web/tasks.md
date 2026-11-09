---

description: "Task list for 001-demo-grading-web"
---

# Tasks: 말하기 평가 AI 서버 + 시연 데모 웹

**Input**: Design documents from `/specs/001-demo-grading-web/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: 포함 — constitution 원칙 V(지표·등급 순수 함수 단위 테스트 필수)와 사용자 요청에 따름.
외부 서비스는 테스트에서 가짜로 대체하고, 실제 호출은 `@pytest.mark.external`로 분리한다.

**Organization**: 사용자 스토리별로 묶었다. 모든 경로는 `ai_part/` 기준이다.
계약 모델은 `ai_schemas.py`에서 import 하며 이 파일은 수정하지 않는다.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 병렬 가능 (다른 파일, 미완료 작업에 의존하지 않음)
- **[Story]**: US1~US5

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 의존성·도구 준비, 외부 서비스 위험 실측(스파이크)

- [X] T001 `pyproject.toml` dependencies에 `pyyaml>=6.0`, `fastapi>=0.162`, `uvicorn[standard]>=0.35`, `httpx>=0.28`, `boto3>=1.40`, `python-multipart>=0.0.20` 추가, dev에 `httpx>=0.28` 유지 후 `uv sync`
- [X] T002 [P] 빈 패키지 생성: `core/grading/__init__.py`, `worker/llm/__init__.py`, `worker/llm/prompts/`, `server/__init__.py`, `demo/__init__.py`, `demo/static/`, `demo/samples/`
- [X] T003 [P] ffmpeg 설치(`winget install Gyan.FFmpeg`) 후 `README.md` 실행 절차에 ffmpeg·서버 실행 명령 추가
- [ ] T004 스파이크 R3: `.env`에 Azure 키 입력 후 `uv run python -m scripts.stt_demo samples/sample_en.wav`로 koreacentral 발음 평가·운율 점수 수신 확인, 결과를 `specs/001-demo-grading-web/research.md` R3에 기록 ⏸ 보류: API 키 필요
- [ ] T005 스파이크 R4: "um/uh"가 들어간 실제 녹음으로 Azure 단어 목록에 필러가 남는지 확인, 안 남으면 `SpeechServiceResponse_PostProcessingOption` 설정 시험, 결과를 `research.md` R4에 기록 ⏸ 보류: API 키 + 필러 포함 실제 녹음 필요
- [ ] T006 스파이크 R6: `OPENAI_API_KEY`로 `gpt-5-mini`(또는 사용 가능한 경량 모델) 호출과 `contracts/llm_output.schema.json` strict 구조화 출력이 받아들여지는지 확인, 결과를 `research.md` R6에 기록 ⏸ 보류: API 키 필요

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 모든 스토리가 쓰는 설정·지표·등급 (순수 함수, 테스트 먼저)

**⚠️ CRITICAL**: 이 단계가 끝나야 사용자 스토리 작업을 시작한다

- [X] T007 `core/config.py`에 필드 추가: `long_pause_sec: float = 2.0`, `filler_words: list[str] = ["um","uh","er","ah","erm","hmm"]`, `min_speech_sec: float = 10.0`, `analysis_timeout_sec: float = 60`, `llm_timeout_sec: float = 25`, `openai_feedback_model: str = "gpt-5-mini"`, `openai_stt_model: str = "whisper-1"`, `callback_token: str | None = None`, `max_upload_bytes`(20MB) 유지 확인; `.env.example`에 대응 키 추가
- [X] T008 [P] opical `backend/core/grading/grade_rules.yaml`을 `core/grading/grade_rules.yaml`로 복사
- [X] T009 [P] 테스트 작성 `tests/test_metrics.py`: filler 개수(소문자·구두점 제거), MATTR(창 25, 단어 수<창이면 전체 TTR, 필러 제외), pause_ratio("(duration_sec − Σ단어 길이) ÷ duration_sec, [0,1]로 자름. duration 0이면 0"), long_pause_count(공백 ≥ 2.0초), 계약 `Metrics` 변환(초 단위·word_count 필러 포함), `GradeFeatures`(filler_per_min, hesitation 3.0초)
- [X] T010 [P] 테스트 작성 `tests/test_grading.py`: 등급 경계(AL·IH·IM3·IM2·IM1), 미달 시 `IL`, fluency None이면 해당 기준 제외 후 비율 계산(Clarification Q1), pass_ratio 0.7, evidence 내용
- [X] T011 [P] `worker/metrics/filler.py` — `count_fillers(words, fillers) -> int`, `is_filler(w, fillers)`
- [X] T012 [P] `worker/metrics/mattr.py` — `moving_average_ttr(tokens, window) -> float`
- [X] T013 [P] `worker/metrics/pause.py` — `speech_span_sec(words)`, `pause_ratio(words)`, `count_long_pauses(words, gap_sec)` (기존 `hesitation.count_hesitations` 재사용 가능)
- [X] T014 `worker/metrics/summary.py` — `contract_metrics(words, settings) -> ai_schemas.Metrics`, `grade_features(words, fluency, settings) -> GradeFeatures`(dataclass) (T011~T013 의존)
- [X] T015 `core/grading/predict.py` — `GradePrediction`(level: OpicLevel, predictor="rule_v1", evidence), `load_rules()`(yaml 캐시), `predict_level(features) -> GradePrediction`, `next_level(level) -> OpicLevel`(최대 AL) (T008 의존)
- [X] T016 `uv run pytest`로 T009·T010 통과 확인, `uv run ruff check .` 통과

**Checkpoint**: 지표·등급이 결정적으로 계산된다

---

## Phase 3: User Story 1 - 녹음하고 예상 등급 받기 (Priority: P1) 🎯 MVP

**Goal**: 데모 화면에서 녹음 → 분석 → 계약 형식 결과(등급·점수·지표·피드백·모범 답안) 표시

**Independent Test**: 질문 선택 → 30초 이상 녹음 → 진행 단계 표시 후 결과 블록 전부 표시. 같은 파일 두 번 분석 시 등급·지표 동일

### Tests for User Story 1

- [X] T017 [P] [US1] `tests/test_evaluate.py`: `LlmEvaluation` 검증(점수 1~5 밖이면 실패, strengths·weaknesses 1~3, corrections 0~3, category 3종), 프롬프트에 질문·텍스트·지표·예상 등급·모범 답안 수준이 들어가고 등급 결정 지시가 없는지, OpenAI 클라이언트 가짜로 정상·형식 위반·예외 처리
- [X] T018 [P] [US1] `tests/test_analysis.py`: 가짜 STT·LLM으로 정상 → `CallbackPayload(status="done")` 계약 검증 통과·`estimated_level`이 규칙 결과와 같음·`ModelAnswer.level`이 한 단계 위; 단어 0개 → `NO_SPEECH`; 10초 미만 → `AUDIO_TOO_SHORT`; LLM 실패 → `LLM_FAILED` retryable=True; `azure_raw` 주면 STT 호출 안 함
- [X] T019 [P] [US1] `tests/test_demo_api.py`: `GET /demo/api/questions` 5개·유형 서로 다름, `POST /demo/api/analyze`(가짜 코어) SSE 이벤트 순서 `convert→stt→metrics→llm→result`, 응답 본문에 키 문자열 없음

### Implementation for User Story 1

- [X] T020 [P] [US1] `worker/stt/azure.py`에 `to_contract_words(words) -> list[ai_schemas.Word]`(ms→초, 소수 3자리)와 `pronunciation(scores) -> ai_schemas.Pronunciation | None` 추가 (기존 `SttResult` 유지)
- [X] T021 [P] [US1] `worker/audio.py` — `ensure_wav_16k_mono(src, workdir) -> Path`: 16kHz·모노·16bit PCM WAV면 그대로, 아니면 ffmpeg 변환, 실패 시 `UnsupportedAudio` 예외
- [X] T022 [P] [US1] `worker/llm/prompts/evaluate_system.md` — 평가 기준(1~5 루브릭), 한국어 총평 2~3문장, 교정 분류 규칙, 모범 답안은 지정 수준·질문 유형에 맞춘 영어 답, "등급은 이미 정해졌으며 바꾸거나 언급하지 말고 설명에만 사용"
- [X] T023 [US1] `worker/llm/evaluate.py` — `LlmEvaluation` pydantic 모델(계약 제약 포함), `evaluate(question, transcript_text, metrics, level, model_answer_level, context, settings) -> LlmEvaluation`: OpenAI strict json_schema, `llm_timeout_sec`, 형식 위반 시 1회 재시도 후 `LlmFailed` 예외 (T022 의존)
- [X] T024 [US1] `worker/analysis.py` — `analyze(wav_path, question, context, *, on_stage=None, azure_raw=None, settings) -> AnalysisOutcome(payload: CallbackPayload, grade_evidence, azure_raw)`: 단계 convert→stt→metrics→llm, data-model §1 오류 코드 매핑, `ProcessingMeta` 채움, 전체 `analysis_timeout_sec`, 로그는 job_id·단계·소요 시간만 (T014·T015·T020·T021·T023 의존)
- [X] T025 [US1] `scripts/analyze_file.py` — `python -m scripts.analyze_file <audio> --question q1`: 변환·분석 후 결과 JSON과 등급 근거 출력 (FR-019)
- [X] T026 [P] [US1] `demo/questions.json` — 질문 5개 `{id, text, type}`: q1 self_intro, q2 description, q3 past_experience, q4 roleplay_ask, q5 comparison (영어 OPIc 스타일 문장)
- [X] T027 [US1] `demo/router.py` — `GET /demo/api/questions`, `POST /demo/api/analyze`(multipart → 임시 파일 → `analyze()`를 스레드에서 실행, `on_stage`를 SSE `stage` 이벤트로, 마지막 `result` 이벤트, 임시 파일 삭제); 데모 context 고정값 `{self_level: 3}`, job_id `demo-<uuid>` (T024 의존)
- [X] T028 [US1] `server/app.py` — FastAPI 앱, `GET /health`, demo 라우터 마운트, `/`에 `demo/static/index.html`, `/demo/static` 정적 파일 (T027 의존)
- [X] T029 [P] [US1] `demo/static/recorder-worklet.js` — AudioWorkletProcessor: Float32 프레임을 메인 스레드로 전달
- [X] T030 [US1] `demo/static/index.html`, `demo/static/style.css` — 질문 목록, 듣기 버튼, 녹음/중지/다시 녹음·타이머, 분석 버튼, 진행 단계 표시, 결과 영역(예상 등급 크게, 발음 3종, 언어 점수 4종 "등급 미반영 참고 점수" 표시, 지표 6종, 텍스트, 총평·잘한 점·약점, 교정 표, 모범 답안), 한국어 UI
- [X] T031 [US1] `demo/static/app.js` — 질문 로드·선택, `speechSynthesis`로 질문 읽기, `AudioContext({sampleRate:16000})`+worklet 녹음 → 16bit PCM WAV Blob 인코딩, 3분 자동 정지, 10초 미만 차단(FR-015), `fetch`+`ReadableStream`으로 SSE 파싱, 결과 렌더링, 진행 중 질문 변경 시 결과 무시 (T029·T030 의존)
- [ ] T032 [US1] `uv run pytest` 통과 후 `uv run uvicorn server.app:app`으로 녹음 흐름 수동 확인 (키 필요) ⏸ 보류: API 키 필요 (키 없이 서버 기동·m4a 변환·STT_FAILED 경로까지 확인함)

**Checkpoint**: MVP — 녹음으로 계약 형식 결과가 화면에 나온다

---

## Phase 4: User Story 2 - 음성 파일 업로드 (Priority: P2)

**Goal**: webm·mp4·m4a·wav 업로드로 같은 결과

**Independent Test**: m4a 업로드 → 결과 표시 / txt·21MB → 안내

- [X] T033 [P] [US2] `tests/test_demo_api.py`에 추가: 지원하지 않는 확장자 → 400 `unsupported_format`, 20MB 초과 → 400 `file_too_large`, 없는 질문 → 400 `unknown_question`
- [X] T034 [US2] `demo/router.py` 업로드 검증: 확장자 ∈ `ai_schemas.AudioFormat`, 크기 ≤ `max_upload_bytes`, `question_id` 존재 — 스트림 시작 전에 400
- [X] T035 [US2] `demo/static/app.js`, `index.html`에 파일 선택 업로드 UI와 400 안내 문구

**Checkpoint**: 녹음·업로드 둘 다 동작

---

## Phase 5: User Story 3 - 샘플 결과 즉시 보기 (Priority: P2)

**Goal**: 네트워크 없이 샘플 3개 즉시 표시·재생

**Independent Test**: 오프라인에서 샘플 선택 → 1초 안에 결과 + "샘플 결과" 표시

- [X] T036 [P] [US3] `tests/test_demo_api.py`에 추가: `GET /demo/api/samples` 목록, `GET /demo/api/samples/{id}` 응답에 `azure_raw` 없음·`sample: true`·payload 계약 검증 통과, 없는 id → 404
- [X] T037 [US3] `scripts/analyze_file.py`에 `--save-sample <id> --label <라벨>`(결과+raw+음성을 `demo/samples/`에 저장)와 `--from-raw <sample.json>`(STT 없이 지표·등급·LLM 재계산, `--no-llm` 시 기존 평가 유지) 추가
- [X] T038 [US3] `demo/router.py`에 `GET /demo/api/samples`, `GET /demo/api/samples/{id}`, `/demo/samples/{id}.wav` 정적 제공
- [X] T039 [US3] `demo/static/app.js`, `index.html`에 샘플 목록·"샘플 결과" 배지·오디오 재생
- [ ] T040 [US3] 준비 녹음 3개(약한·중간·강한)로 샘플 생성, 등급이 낮은 순서인지 확인(SC-004), 안 맞으면 `--from-raw`로 `core/grading/grade_rules.yaml` 조정하고 변경 이유를 커밋 메시지에 기록 (녹음 필요) ⏸ 보류: 준비 녹음 3개 + API 키 필요

**Checkpoint**: 시연 안전장치 준비 완료

---

## Phase 6: User Story 4 - 백엔드 연동용 AI 서버 (Priority: P2)

**Goal**: `POST /ai/analyze` 202 → S3 다운로드 → 분석 → 콜백

**Independent Test**: 가짜 S3·가짜 콜백으로 202 후 계약 검증 통과 콜백 수신

- [X] T041 [P] [US4] `tests/test_server.py`: 올바른 `AnalyzeRequest` → 202 `AnalyzeAccepted`; 진행 중인 같은 `(job_id, attempt)` → 분석 1회만; S3 키 없음 → 콜백 `failed/AUDIO_NOT_FOUND`; 콜백 5xx 두 번 후 성공 → 3번 호출; `callback_token` 설정 시 `X-AI-Callback-Token` 헤더; 콜백 본문 `CallbackPayload` 검증 통과 (S3·코어·HTTP 가짜)
- [X] T042 [P] [US4] `server/callback.py` — `send_callback(url, payload, token)`: httpx POST, 실패 시 1·2·4초 간격 최대 3회 재시도, 로그는 job_id·attempt·상태 코드만
- [X] T043 [US4] `server/jobs.py` — `JobRunner`: 진행 중 `(job_id, attempt)` 집합으로 중복 방지, 스레드 풀(최대 2), boto3로 S3 → 임시 파일(`aws_endpoint_url` 설정 시 LocalStack), `ensure_wav_16k_mono` → `analyze()` → `send_callback()`, `finally`에서 임시 파일 삭제; `NoSuchKey` → `AUDIO_NOT_FOUND` (T042 의존)
- [X] T044 [US4] `server/app.py`에 `POST /ai/analyze` 추가: `AnalyzeRequest` 검증 → `JobRunner.submit()` → 202 `AnalyzeAccepted` (T043 의존)
- [X] T045 [P] [US4] `scripts/fake_callback.py` — 받은 본문을 `CallbackPayload`로 검증해 출력하는 로컬 콜백 서버, `samples/request.json` 예시 요청 추가

**Checkpoint**: 백엔드가 계약대로 붙을 수 있다

---

## Phase 7: User Story 5 - 실패해도 시연이 멈추지 않기 (Priority: P3)

**Goal**: Azure 실패 → whisper `done`, LLM·STT 실패 → 안내와 다음 행동

**Independent Test**: Azure 키를 틀리게 → "발음 평가 없음" 정상 결과 / 모델명을 틀리게 → `LLM_FAILED` 안내

- [X] T046 [P] [US5] `tests/test_analysis.py`에 추가: Azure 예외 → whisper 사용·`pronunciation=None`·`meta.stt_provider="whisper"`·`done`; 둘 다 실패 → `STT_FAILED` retryable=True; 시간 초과 → `TIMEOUT`; 그 밖 예외 → `INTERNAL`, 메시지에 텍스트 없음
- [X] T047 [US5] `worker/stt/whisper.py` — `transcribe(wav_path, settings) -> SttResult`(engine whisper): `verbose_json` + `timestamp_granularities=["word"]`, 초→ms 변환, 점수 없음
- [X] T048 [US5] `worker/analysis.py`에 Azure 실패 → whisper 대체, STT 모두 실패·타임아웃·기타 예외 매핑 반영 (T047 의존)
- [X] T049 [US5] `demo/static/app.js`에 오류 코드별 안내 문구(AUDIO_TOO_SHORT·NO_SPEECH: 다시 녹음 / LLM_FAILED·STT_FAILED·TIMEOUT: 다시 시도 + 샘플 보기 / UNSUPPORTED_FORMAT: 다른 파일), whisper 결과면 "발음 평가 없음(예비 인식)" 배지

**Checkpoint**: 모든 스토리 동작

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T050 [P] `tests/test_external.py` — `@pytest.mark.external`: Azure 실제 인식(sample_en.wav), whisper 실제 인식, OpenAI 실제 평가 → 계약 검증 통과
- [X] T051 [P] 로그 점검: `worker/`, `server/`, `demo/`에서 받아쓴 텍스트·음성·키가 로그·오류 메시지에 들어가는 곳이 없는지 grep으로 확인 (FR-017·018)
- [X] T052 [P] `README.md` 갱신: 구조(코어/서버/데모), 실행, 계약 파일 규칙, opical 이식 목록(`worker/**`, `core/grading/**`, `core/config.py` 추가 필드)
- [ ] T053 quickstart.md 시나리오 전부 실행, SC-001(10회 중 9회 30초 이내)·SC-002·SC-003(5회 동일)·SC-007·SC-008 측정 결과를 `specs/001-demo-grading-web/quickstart.md` 하단에 기록 ⏸ 보류: API 키 + 리허설 필요
- [X] T054 `uv run ruff check .`와 `uv run pytest` 최종 통과

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)**: 바로 시작. T004~T006은 키가 있어야 하며, 결과에 따라 설정값만 바뀌므로 Phase 2 이후와 병행 가능
- **Foundational (2)**: Setup T001·T002 뒤. 모든 스토리를 막음
- **US1 (3)**: Phase 2 뒤. MVP
- **US2 (4)**, **US3 (5)**: US1의 `demo/router.py`·화면 위에 추가 — US1 뒤
- **US4 (6)**: Phase 2 + T024(`analyze`) 뒤. 데모 화면과 무관하므로 US2·US3와 병렬 가능
- **US5 (7)**: T024 뒤. T049만 US1 화면에 의존
- **Polish (8)**: 원하는 스토리 완료 뒤

### Within Each User Story

- 테스트 먼저 작성해 실패 확인 → 구현
- 코어(`worker/`) → 어댑터(`demo/`, `server/`) → 화면

### Parallel Opportunities

- Phase 2: T008~T013 동시 진행 (서로 다른 파일)
- US1: T017~T019 테스트, T020·T021·T022·T026·T029 동시 진행
- US4 전체와 US2·US3는 다른 사람이 병렬 진행 가능

---

## Parallel Example: User Story 1

```text
Task: "tests/test_evaluate.py 작성"
Task: "tests/test_analysis.py 작성"
Task: "tests/test_demo_api.py 작성"

Task: "worker/audio.py ensure_wav_16k_mono"
Task: "worker/llm/prompts/evaluate_system.md"
Task: "demo/questions.json"
Task: "demo/static/recorder-worklet.js"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup (스파이크는 키 받는 대로)
2. Phase 2 Foundational
3. Phase 3 US1 → 녹음 시연 가능 상태에서 멈추고 검증

### Incremental Delivery

1. US1 → 시연 가능
2. US3 샘플 → 시연 안전장치 (시연 일정이 촉박하면 US2보다 먼저)
3. US2 업로드 → US5 실패 안내 → US4 AI 서버(백엔드 연동 시점에 맞춰)

---

## Notes

- `ai_schemas.py`는 수정하지 않는다 — 계약 변경이 필요하면 백엔드와 합의 후 양쪽 반영
- 키가 필요한 작업: T004~T006, T032, T040, T050, T053
- 녹음 자료가 필요한 작업: T005, T040
- 작업 단위로 커밋한다
