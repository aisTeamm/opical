# Quickstart: 말하기 평가 시연 데모 웹 검증

**Feature**: [spec.md](./spec.md) | 계약: [contracts/api.md](./contracts/api.md)

## 준비

1. `uv`, ffmpeg 설치 (`winget install astral-sh.uv`, `winget install Gyan.FFmpeg`)
2. `ai_part/`에서 `uv sync`
3. `.env` 작성: `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`, `OPENAI_API_KEY`
   (선택: `OPENAI_FEEDBACK_MODEL`)

## 1. 단위 테스트 (키 없이)

```
uv run ruff check .
uv run pytest
```

기대: 지표·등급·결과 상태 결정·API(외부 호출은 가짜로 대체) 테스트 모두 통과.

## 2. 외부 연동 스모크 (키 필요)

```
uv run pytest -m external
uv run python -m scripts.stt_demo samples/sample_en.wav
```

기대: Azure 인식 텍스트와 발음 점수 4종 출력. 실패하면 리전 지원 여부 확인 ([research.md](./research.md) R3).

## 3. 파일 하나 전체 분석 (화면 없이, FR-019)

```
uv run python -m scripts.analyze_file samples/sample_en.wav --question q1
```

기대: 지표, 예상 등급과 근거, 피드백 JSON 출력. 같은 명령을 두 번 실행하면 등급·지표 동일(SC-003).

`--from-raw <결과.json>`: STT 없이 지표·등급만 다시 계산.

## 4. 데모 웹

```
uv run uvicorn server.app:app --port 8000
```

브라우저(Chrome/Edge)에서 `http://localhost:8000`:

| 시나리오 | 확인 |
|---|---|
| US1 녹음 | 질문 선택 → 30초 이상 녹음 → 분석 → 진행 단계 표시 후 결과 블록 5종 (30초 이내, SC-001) |
| US2 업로드 | m4a 업로드 → 같은 결과. 21MB 파일·txt 파일 → 안내 문구 |
| US3 샘플 | 네트워크 끊고 샘플 선택 → 1초 안에 결과 + "샘플 결과" 표시 (SC-002), 재생 가능 |
| US5 실패 | `AZURE_SPEECH_KEY`를 틀리게 → 정상 결과 + "발음 평가 없음(예비 인식)" / `OPENAI_FEEDBACK_MODEL`을 없는 이름으로 → `LLM_FAILED` 안내 + 다시 시도·샘플 버튼 |
| 짧은 답변 | 5초 녹음 → 분석 전 차단 안내 |
| 키 노출 | 개발자 도구 Network·Sources에서 키 문자열 검색 → 없음 (SC-007) |

## 5. AI 서버 (US4)

LocalStack(opical `docker-compose`)에 음성을 올리고, 가짜 콜백 서버를 띄운 뒤 계약 요청을 보낸다.

```
uv run python -m scripts.fake_callback --port 9000        # 받은 CallbackPayload를 계약으로 검증해 출력
curl -X POST localhost:8000/ai/analyze -H "Content-Type: application/json" -d @samples/request.json
```

기대: 즉시 `202 {"accepted": true}`, 잠시 뒤 콜백 서버에 `status: done` 출력·계약 검증 통과(SC-008).
없는 키로 요청 → `failed / AUDIO_NOT_FOUND`.

## 6. 리허설

- 수준이 다른 준비 녹음 3개의 등급이 낮은 순서대로 나오는지 (SC-004)
- 10회 연속 분석 중 9회 이상 30초 이내 (SC-001)
