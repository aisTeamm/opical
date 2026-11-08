# Implementation Plan: 말하기 평가 AI 서버 + 시연 데모 웹

**Branch**: `001-demo-grading-web` | **Date**: 2026-11-08 (rev 2) | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-demo-grading-web/spec.md` + 공용 계약 `ai_schemas.py`

## Summary

분석 코어 하나(`worker/analysis.py`)가 음성 파일과 계약 `AnalyzeRequest` 정보를 받아 계약 `CallbackPayload`를
돌려준다: Azure 발음 평가(실패 시 whisper) → 계약 지표 + 등급용 내부 지표 → 규칙(`rule_v1`) 예상 등급 →
OpenAI 구조화 출력으로 항목 점수·총평·교정·모범 답안. 이 코어를 세 입구가 공유한다:
(1) 백엔드용 AI 서버 `POST /ai/analyze`(202 + 콜백), (2) 시연 데모 웹 `/demo`(SSE 진행 표시),
(3) CLI `scripts/analyze_file.py`. 단일 FastAPI 프로세스로 로컬 시연한다.

## Technical Context

**Language/Version**: Python 3.12, 바닐라 JavaScript ES2022 (빌드 없음)

**Primary Dependencies**: pydantic ≥2 (계약), pydantic-settings ≥2.16, azure-cognitiveservices-speech ≥1.45,
openai ≥2.0, pyyaml ≥6.0, fastapi ≥0.162, uvicorn[standard] ≥0.35, httpx ≥0.28(콜백 전송),
boto3 ≥1.40(S3), python-multipart(데모 업로드). 외부 바이너리 ffmpeg

**Storage**: N/A — 결과 저장 없음. S3/업로드 음성은 임시 파일로 받아 분석 후 삭제. 샘플만 `demo/samples/`

**Testing**: pytest (+ FastAPI TestClient), ruff. 외부 호출 테스트는 `@pytest.mark.external`

**Target Platform**: Windows 11 노트북 로컬 실행(시연), Linux 컨테이너(추후 배포), Chrome/Edge

**Project Type**: web-service (AI 서버 + 데모 정적 페이지, 단일 프로세스)

**Performance Goals**: 1분 답변 30초 이내(SC-001), 샘플 표시 1초 이내(SC-002)

**Constraints**: 전체 분석 60초 타임아웃(LLM 단독 25초), 업로드 20MB·녹음 3분, 최소 말한 시간 10초,
키·토큰은 서버 밖으로 나가지 않음, 음성·텍스트 전문 로그 금지, `ai_schemas.py` 수정 금지

**Scale/Scope**: 시연 동시 1명, AI 서버 동시 분석 2건(스레드 풀), 질문 5개, 샘플 3개

미확정 항목은 [research.md](./research.md)에서 결정했다. 남은 위험(R3 리전, R4 필러, R6 모델명)은 Setup 스파이크에서 실측한다.

## Constitution Check (v1.1.0)

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 원칙 | 설계 반영 | 결과 |
|---|---|---|
| I. 결정적 등급 | `estimated_level`은 `core/grading/predict.py`만 채움. LLM 출력 스키마에 등급 없음, 모범 답안 수준도 코드가 정함 | ✅ |
| II. 문법 제외 | 등급 입력 = `GradeFeatures`(wpm·filler/min·머뭇거림·MATTR·fluency·길이). 문법 점수는 참고 표시만 | ✅ |
| III. STT 원본 재사용 | `analyze(..., azure_raw=...)`가 주어지면 STT 생략. 샘플 JSON에 raw 보존, CLI `--from-raw` | ✅ |
| IV. 데이터 계약 | 모든 출력은 `ai_schemas.CallbackPayload`로 만들고 검증. 오류 코드 8종 매핑 표(data-model §1) | ✅ |
| V. 설정 기반 순수 지표 | `long_pause_sec`, `filler_words`, `min_speech_sec`, 타임아웃, 모델명, 콜백 토큰을 `Settings`로. 지표·등급 순수 함수 + 테스트 | ✅ |
| VI. 이식 가능한 구조 | 코어는 `worker/`·`core/`, 어댑터는 `server/`(AI 서버), 시연 전용 `demo/`·`scripts/`. 코어는 어댑터를 import 안 함 | ✅ |
| VII. 비밀 키 격리 | 키·토큰은 `Settings`에서만. `AnalyzeError.message`·SSE·로그에 키·음성·텍스트 미포함 | ✅ |

**Phase 1 재검토**: data-model·contracts 반영 후 위반 없음.

## Project Structure

### Documentation (this feature)

```text
specs/001-demo-grading-web/
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/
│   ├── api.md                    # AI 서버 + 데모 HTTP/SSE
│   └── llm_output.schema.json    # 언어 모델 구조화 출력
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root = ai_part/)

```text
ai_schemas.py                     # 공용 계약 (수정 금지, 그대로 import)

core/                             # 코어 — opical/backend/core 경로와 동일
├── config.py                     # + long_pause_sec, filler_words, min_speech_sec, analysis_timeout_sec,
│                                 #   llm_timeout_sec, openai_feedback_model, openai_stt_model, callback_token
└── grading/
    ├── grade_rules.yaml          # opical rule_v1 복사
    └── predict.py                # predict_level(GradeFeatures) -> GradePrediction

worker/                           # 코어 — opical/backend/worker 경로와 동일
├── audio.py                      # ensure_wav_16k_mono(): 검사 + ffmpeg 변환
├── analysis.py                   # analyze(wav, question, context, on_stage, azure_raw) -> AnalysisOutcome
├── stt/
│   ├── azure.py                  # 기존
│   └── whisper.py                # 예비 STT
├── metrics/
│   ├── types.py, wpm.py, hesitation.py   # 기존
│   ├── filler.py, mattr.py, pause.py
│   └── summary.py                # contract_metrics(), grade_features()
└── llm/
    ├── evaluate.py               # LlmEvaluation 모델 + OpenAI 호출
    └── prompts/evaluate_system.md

server/                           # HTTP AI 서버 어댑터
├── app.py                        # FastAPI 앱 생성, /health, /ai/analyze, demo 라우터 마운트
├── jobs.py                       # 백그라운드 실행·중복 방지·S3 다운로드·임시 파일 정리
└── callback.py                   # 콜백 전송 + 재시도 + 토큰 헤더

demo/                             # 시연 전용
├── router.py                     # /demo/api/*, SSE
├── questions.json
├── samples/                      # <id>.json + <id>.wav
└── static/ index.html, style.css, app.js, recorder-worklet.js

scripts/
├── stt_demo.py                   # 기존
└── analyze_file.py               # 전체 분석·--from-raw·--save-sample

tests/
├── test_stt_azure.py             # 기존
├── test_metrics.py               # filler, mattr, pause, summary, wpm, hesitation
├── test_grading.py
├── test_evaluate.py              # LLM 출력 검증·프롬프트 구성 (OpenAI 가짜)
├── test_analysis.py              # 오류 코드 매핑·whisper 대체·계약 검증 (STT·LLM 가짜)
├── test_server.py                # /ai/analyze 202·중복·콜백 재시도·토큰
├── test_demo_api.py              # 업로드 400·SSE 순서·샘플·키 미노출
└── test_external.py              # @external
```

**Structure Decision**: 단일 프로젝트. 코어(`worker/`, `core/`)는 계약 모델만 입출력으로 써서 HTTP 서버와
opical SQS 워커 어느 쪽에도 붙일 수 있게 한다. 데모 라우터는 같은 앱에 붙여 프로세스 하나로 시연한다.

## 구현 단계

1. **Setup + 스파이크** — 의존성, ffmpeg, 키. Azure 리전·필러, OpenAI 모델·스키마 실측.
2. **기반** — Settings, 등급 규칙, 지표·등급 순수 함수(테스트 먼저).
3. **US1** — STT 어댑터·LLM 평가·분석 코어 → 데모 녹음 흐름(SSE, 결과 화면). CLI.
4. **US2** 업로드 / **US3** 샘플 / **US4** AI 서버(202·S3·콜백) / **US5** 실패 안내.
5. **마무리** — 외부 연동 테스트, 리허설(SC 측정), 이식 목록.

## Risks

| 위험 | 대응 |
|---|---|
| koreacentral 발음 평가 미지원 | 스파이크 확인, 지원 리전 리소스로 교체(설정만) |
| Azure 필러 제거 | TrueText 비활성화 시험, 안 되면 필러 수 과소를 알고 진행 |
| LLM 실패 = 전체 failed (계약상 부분 결과 없음) | LLM 1회 재시도, 25초 타임아웃, 데모는 다시 시도·샘플 안내 |
| 계약과 opical 구조 불일치(HTTP vs SQS) | 코어를 계약 입출력으로 분리, 배포 형태는 팀 결정 |
| rule_v1 기준값 부정확 | 준비 녹음 `--from-raw` 재계산으로 yaml만 조정 |

## Complexity Tracking

위반 없음.
