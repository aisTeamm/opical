# Tasks: Azure 비활성화 + 데모 모델 전환

**Input**: `specs/002-openai-model-switch/` (plan, spec, research, data-model, contracts)

**Tests**: 포함 (constitution 원칙 V). 외부 호출은 가짜, 실제 호출은 `@pytest.mark.external`.

## Phase 1: Setup

- [X] T001 `core/config.py`에 추가: `azure_enabled: bool = False`, `openai_stt_model = "gpt-4o-mini-transcribe"`, `openai_stt_fallback_model = "whisper-1"`, `stt_prompt`, `timing_source: Literal["vad","words"] = "vad"`, `vad_frame_ms=30`, `vad_margin_db=12.0`, `vad_floor_dbfs=-50.0`, `vad_merge_gap_ms=150`, `vad_min_speech_ms=100`; `.env.example`에 `AZURE_ENABLED=false` 추가
- [X] T002 [P] `core/models.yaml` — stt: gpt-4o-mini-transcribe(빠름, 기본), gpt-4o-transcribe(정확), gpt-transcribe(최신), whisper-1(단어 시각, word_timestamps true); llm: gpt-5-nano(빠름, minimal), gpt-5-mini(균형, low, 기본), gpt-5(고품질, low); fallback_stt whisper-1
- [X] T003 스파이크 `scripts/model_spike.py` 작성 — `/v1/models`와 목록 교집합 출력, 받아쓰기 모델별 텍스트·필러 수·단어 시각 지원·소요 시간 비교 ⏸ 실행은 API 키 필요

## Phase 2: Foundational

- [X] T004 [P] 테스트 `tests/test_vad.py`: 합성 신호(사인 버스트 + 무음)에서 구간 검출, 짧은 틈 병합, 짧은 잡음 제거, 완전 무음 → 빈 목록
- [X] T005 [P] 테스트 `tests/test_metrics.py` 갱신: tokens + SpeechTiming 기반 계약 지표·등급 지표, from_words/from_segments
- [X] T006 [P] 테스트 `tests/test_model_catalog.py`: 로딩, 기본값·예비값이 목록 안에 있는지 검증, 종류별 조회, 없는 id 거부
- [X] T007 [P] `worker/metrics/vad.py` — `speech_segments(samples, rate, frame_ms, margin_db, floor_dbfs, merge_gap_ms, min_speech_ms) -> list[tuple[int,int]]`
- [X] T008 [P] `worker/metrics/timing.py` — `SpeechTiming(span_sec, speech_sec, gaps_sec)`, `from_segments()`, `from_words()`; `worker/metrics/text.py` — `tokenize()`
- [X] T009 `worker/metrics/summary.py` — `contract_metrics(tokens, timing, s)`, `grade_features(tokens, timing, fluency, s)`; `worker/metrics/pause.py` 삭제 (T007·T008 의존)
- [X] T010 [P] `core/model_catalog.py` — `ModelOption`, `load_catalog()`(yaml, 검증), `get(kind, id)`, `defaults()`
- [X] T011 `worker/audio.py`에 `load_pcm(path) -> (np.ndarray float32, rate)` 추가

## Phase 3: US1 — Azure 없이 분석 (P1)

- [X] T012 [P] [US1] 테스트 `tests/test_openai_stt.py`: word_timestamps 모델은 verbose_json+word, 그 외 json; prompt·language 전달; raw 보존·재파싱 동일
- [X] T013 [US1] 테스트 `tests/test_analysis.py` 갱신: conftest 음성을 합성 말소리로, Azure 꺼짐이면 Azure 미호출, 선택 모델 실패 → 예비 모델·`stt_provider` 기록, stt_raw 재사용 시 받아쓰기 미호출, timings, NO_SPEECH/AUDIO_TOO_SHORT를 VAD 기준으로
- [X] T014 [P] [US1] `worker/stt/openai_stt.py` — `transcribe(wav, model, s, client=None) -> SttResult`(raw = 응답 dict), `parse(data, model)`; `worker/stt/whisper.py` 삭제
- [X] T015 [P] [US1] `worker/stt/raw.py` — `to_raw(stt) -> {"engine","data"}`, `from_raw(raw, catalog) -> SttResult`, 레거시 `azure_raw` 변환
- [X] T016 [US1] `worker/analysis.py` — `azure_enabled` 분기, `stt_model`/`llm_model` 인자, `stt_raw` 재사용, VAD/words 타이밍, `AnalysisOutcome`에 `stt_raw`·`timings_ms`·`models` 추가, NO_SPEECH(tokens 없음 또는 구간 없음)·AUDIO_TOO_SHORT(span) (T009·T014·T015 의존)
- [X] T017 [US1] `worker/llm/evaluate.py` — `model`, `reasoning_effort` 인자 (없으면 설정·생략)
- [X] T018 [US1] `scripts/analyze_file.py`·`demo/samples_store.py` — `stt_raw` 저장/읽기, 레거시 `azure_raw` 호환, `--stt-model`/`--llm-model` 옵션
- [X] T019 [US1] `server/jobs.py`·`tests/test_server.py` 새 analyze 인자에 맞게 확인

## Phase 4: US2 — 버튼으로 모델 바꾸기 (P1)

- [X] T020 [P] [US2] 테스트 `tests/test_demo_api.py`: `/demo/api/models`(가용성 가짜, 실패 시 verified false), analyze의 `unknown_model` 400, 선택 모델이 analyze에 전달, 결과 이벤트에 `models`·`timings_ms`·`stt_raw`
- [X] T021 [US2] `demo/models.py` — `available_ids()`(OpenAI `models.list()`, 10분 캐시, 실패 시 None), `models_view(s)`
- [X] T022 [US2] `demo/router.py` — `GET /demo/api/models`, analyze `stt_model`·`llm_model` 검증·전달, 결과 이벤트 필드 추가
- [X] T023 [US2] `demo/static/index.html`·`style.css`·`app.js` — 모델 버튼 그룹(받아쓰기·평가), localStorage 기억, 사용 불가 비활성·"확인 안 됨" 표시, 결과에 모델·단계 시간, 발음 영역 "발음 평가 꺼짐"

## Phase 5: US3 — 다른 평가 모델로 다시 평가 (P2)

- [X] T024 [P] [US3] 테스트: analyze에 `stt_raw` 전달 시 받아쓰기 생략·stage `stt` reused, 잘못된/900KB 초과 `stt_raw` → 400 `invalid_stt_raw`, 샘플 상세에 `stt_raw`
- [X] T025 [US3] `demo/router.py` — `stt_raw` 폼 필드 검증·전달, 샘플 상세에 `stt_raw`
- [X] T026 [US3] `demo/static/app.js`·`index.html` — 결과 화면 "다른 평가 모델로 다시 평가"(평가 모델 버튼 + 실행), 진행 표시 "재사용", 샘플도 지원

## Phase 6: Polish

- [X] T027 [P] `.specify/memory/constitution.md` v1.2.0 — 원칙 III 일반화, 기술 제약의 STT 문구
- [X] T028 [P] `README.md` — Azure 꺼짐 기본, 모델 목록 관리법, 스파이크
- [X] T029 [P] `tests/test_external.py` — OpenAI 받아쓰기 모델별·전체 분석(Azure 꺼짐)
- [X] T030 `uv run ruff check .`·`uv run pytest` 통과, 키 없이 서버 기동·`/demo/api/models` 확인
- [ ] T031 quickstart 시나리오·SC-001~006 측정 ⏸ API 키·준비 녹음 필요

## Dependencies

- Phase 1 → Phase 2 → US1 → US2 → US3 → Polish
- T004~T008, T010 병렬 가능. US2의 T021은 US1과 병렬 가능
- 키가 필요한 것: T003 실행, T029 실행, T031
