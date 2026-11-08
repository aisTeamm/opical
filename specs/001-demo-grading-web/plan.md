# Implementation Plan: 말하기 평가 시연 데모 웹

**Branch**: `001-demo-grading-web` | **Date**: 2026-11-08 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-demo-grading-web/spec.md`

## Summary

질문을 고르고 영어 답변을 녹음·업로드하면, 서버가 Azure 발음 평가로 받아쓰고, 말하기 지표 5종을 계산하고,
규칙(`rule_v1`)으로 예상 등급을 결정적으로 매긴 뒤, OpenAI 구조화 출력으로 항목 점수와 피드백을 만들어
한 화면에 보여주는 로컬 시연 데모다. 분석 로직(`worker/`, `core/`)은 opical로 그대로 이식할 수 있게 만들고,
웹 서버·화면(`demo/`)과 보조 스크립트(`scripts/`)는 시연 전용으로 분리한다. 진행 단계는 SSE로 스트리밍하고,
외부 서비스 실패는 예비 STT·부분 결과·샘플 결과로 흡수한다.

## Technical Context

**Language/Version**: Python 3.12 (백엔드), 바닐라 JavaScript ES2022 (브라우저, 빌드 없음)

**Primary Dependencies**: azure-cognitiveservices-speech ≥1.45, openai ≥2.0, pydantic-settings ≥2.16,
pyyaml ≥6.0, fastapi ≥0.162, uvicorn[standard] ≥0.35, python-multipart(데모 전용). 외부 바이너리 ffmpeg(업로드 변환)

**Storage**: N/A — 결과 저장 없음. 업로드 임시 파일은 분석 후 삭제. 샘플만 `demo/samples/`에 파일로 둠

**Testing**: pytest (+ httpx TestClient), ruff. 외부 호출 테스트는 `@pytest.mark.external`

**Target Platform**: Windows 11 노트북 로컬 실행, Chrome/Edge 최신

**Project Type**: web-service (단일 FastAPI 프로세스 + 정적 단일 페이지)

**Performance Goals**: 1분 답변 분석 30초 이내(SC-001), 샘플 표시 1초 이내(SC-002)

**Constraints**: 전체 분석 60초 타임아웃, 녹음 최대 3분·업로드 최대 20MB, 최소 말한 시간 10초,
키는 서버 프로세스 밖으로 나가지 않음, 음성·텍스트 전문 로그 금지

**Scale/Scope**: 동시 사용자 1명, 질문 5개, 샘플 3개, 화면 1장

미확정 항목은 [research.md](./research.md)에서 모두 결정했다. 남은 위험 2건(R3 리전 지원, R4 필러 제거)은
첫 작업(스파이크)에서 실측으로 확인한다.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 원칙 | 설계 반영 | 결과 |
|---|---|---|
| I. 결정적 등급 판정 | 등급은 `core/grading/predict.py`(rule_v1)만 계산. LLM 스키마에 등급 필드 없음, LLM은 계산된 등급을 입력으로 받아 설명만 함 | ✅ |
| II. 문법 오류 제외 | 등급 입력은 지표 5종 + 발음 유창성뿐. 문법 점수는 피드백의 참고 점수로만 표시 | ✅ |
| III. STT 원본 재사용 | `azure_raw`를 샘플 JSON에 보존, `scripts/analyze_file.py --from-raw`로 STT 없이 재계산. 단계 함수는 멱등 | ✅ |
| IV. 상태 계약 | 결과 상태는 JobStatus 중 succeeded/partial/failed만 사용. Azure 실패 → whisper → partial, LLM 실패 → partial | ✅ |
| V. 설정 기반 순수 지표 | 필러 목록·최소 말한 시간·타임아웃·모델명을 `Settings`에 추가. 지표·등급 함수는 순수 함수 + 단위 테스트 | ✅ |
| VI. 이식 가능한 구조 | `worker/`, `core/`는 opical/backend 경로와 동일. `demo/`, `scripts/`만 이식 제외, 이식 대상은 이들을 import 하지 않음 | ✅ |
| VII. 비밀 키 격리 | 키는 `.env` → `Settings`에서만 읽음. 응답·SSE 오류 메시지에 키·음성·텍스트 미포함. 로그는 단계·소요 시간만 | ✅ |

**Phase 1 재검토**: data-model·contracts 작성 후 다시 확인 — 위반 없음. Complexity Tracking 불필요.

## Project Structure

### Documentation (this feature)

```text
specs/001-demo-grading-web/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md                 # 데모 HTTP/SSE 계약
│   └── feedback.schema.json   # LLM 구조화 출력 스키마
├── checklists/requirements.md
└── tasks.md                   # /speckit-tasks 산출물
```

### Source Code (repository root = ai_part/)

```text
core/                                  # → opical/backend/core (이식)
├── config.py                          # 필드 추가: openai_feedback_model, openai_stt_model,
│                                      #   filler_words, min_speech_sec, analysis_timeout_sec
├── enums.py                           # opical에서 복사 (JobStatus, SttEngine, Predictor, QuestionType)
├── schemas/analysis.py                # AnalysisResult 등 pydantic 모델
└── grading/
    ├── grade_rules.yaml               # opical rule_v1 복사
    └── predict.py                     # predict_grade(metrics, fluency) -> GradePrediction

worker/                                # → opical/backend/worker (이식)
├── audio.py                           # to_wav_16k_mono(): 검사 + ffmpeg 변환
├── analysis.py                        # analyze(wav, question, on_stage) -> AnalysisResult (단계 조립·상태 결정)
├── stt/
│   ├── azure.py                       # 기존 (연속 인식 + 발음 평가)
│   └── whisper.py                     # 예비 STT → Transcript(engine=whisper)
├── metrics/
│   ├── types.py, wpm.py, hesitation.py  # 기존
│   ├── filler.py                      # count_fillers()
│   ├── mattr.py                       # moving_average_ttr()
│   └── summary.py                     # compute_metrics(words, settings) -> SpeechMetrics
└── llm/
    ├── feedback.py                    # generate_feedback() — OpenAI 구조화 출력
    └── prompts/feedback_system.md

demo/                                  # 시연 전용 (이식 안 함)
├── app.py                             # FastAPI: /api/questions, /api/samples, /api/analyze(SSE), 정적 파일
├── questions.json                     # 고정 질문 5개
├── samples/                           # <id>.json + <id>.wav (3개)
└── static/
    ├── index.html, style.css
    ├── app.js                         # 화면 상태·SSE 읽기·결과 렌더링
    └── recorder-worklet.js            # 16kHz PCM 캡처 → WAV 인코딩

scripts/                               # 시연·보정 전용 (이식 안 함)
├── stt_demo.py                        # 기존
└── analyze_file.py                    # 파일 하나 전체 분석, --from-raw 재계산, 샘플 생성

tests/
├── test_stt_azure.py                  # 기존
├── test_metrics.py                    # filler, mattr, summary (+ opical 기존 wpm/hesitation)
├── test_grading.py                    # 등급 경계·판정 불가 기준 제외·below_IM1
├── test_analysis.py                   # 상태 결정 (STT·LLM 가짜 대체)
├── test_feedback.py                   # 스키마 검증, 프롬프트에 등급 포함·등급 필드 없음
├── test_demo_api.py                   # 업로드 검증 400, SSE 이벤트 순서, 키 미노출
└── test_external.py                   # @external: Azure·whisper·OpenAI 실제 호출
```

**Structure Decision**: 단일 프로젝트. opical/backend와 같은 `core/`·`worker/` 경로에 이식 대상 코드를 두고,
`demo/`(웹)와 `scripts/`(CLI)는 시연 전용으로 분리한다. 프론트 빌드 도구는 쓰지 않는다 — 화면 1장이고
opical 프론트(React)로 이식하는 대상이 아니기 때문이다.

## 구현 단계 (tasks 생성 기준)

1. **스파이크** — 키 설정 후 `stt_demo`로 리전 지원(R3)·필러 보존(R4) 확인, `gpt-5-mini` 사용 가능 확인.
   결과를 research.md에 반영.
2. **기반** — 의존성 추가, `Settings` 필드, enums·schemas 복사/작성.
3. **분석 코어(US1의 서버 부분)** — 지표(filler·mattr·summary) → 등급 → whisper 예비 → LLM 피드백 →
   `worker/analysis.py` 조립. 각 단계 단위 테스트 먼저.
4. **CLI** — `scripts/analyze_file.py` (FR-019) — 화면 없이 전체 흐름 검증.
5. **데모 웹 US1** — `/api/questions`, `/api/analyze`(SSE), 녹음 → 결과 화면.
6. **US2 업로드**, **US3 샘플**(샘플 3개 생성 포함), **US4 부분 실패 표시**.
7. **리허설** — quickstart 시나리오 전부, SC-001~007 측정.

## Risks

| 위험 | 영향 | 대응 |
|---|---|---|
| koreacentral 발음 평가 미지원 | 발음 점수·등급(fluency) 없음 | 스파이크에서 확인, 지원 리전 리소스로 교체 (설정만 변경) |
| Azure가 필러 제거 | 분당 필러 수 과소 | TrueText 비활성화 시험, 안 되면 참고값 표시 |
| OpenAI strict 스키마가 `minItems`·`minimum` 등 일부 키워드 거부 | LLM 단계 오류 | API 거부 시 해당 키워드를 빼고, 같은 제약을 서버 pydantic 검증으로 확인 |
| LLM 지연(>20초) | SC-001 미달 | LLM에 타임아웃(15초), 초과 시 llm_failed partial |
| rule_v1 기준값이 실제 녹음과 안 맞음 | 등급 순서 역전(SC-004) | 준비 녹음으로 `--from-raw` 재계산하며 yaml만 조정 (opical 보정 기록으로 공유) |

## Complexity Tracking

위반 없음.
