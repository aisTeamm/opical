# Quickstart: Azure 비활성화 + 모델 전환 검증

준비: `.env`에 `OPENAI_API_KEY`만 있으면 된다(`AZURE_SPEECH_KEY` 불필요, `AZURE_ENABLED` 기본 false).

## 1. 단위 테스트 (키 없이)

```
uv run ruff check .
uv run pytest
```

## 2. 스파이크 (키 필요)

```
uv run python -m scripts.model_spike samples/sample_en.wav
```

기대: 계정에서 쓸 수 있는 목록 모델 표시, 받아쓰기 모델별 텍스트·필러 보존 여부·단어 시각 지원 여부·소요 시간 출력.

## 3. 데모

```
uv run uvicorn server.app:app --port 8000
```

| 시나리오 | 확인 |
|---|---|
| US1 | 녹음 분석 → `done`, 발음 영역 "발음 평가 꺼짐", 서버 로그에 azure 없음 |
| US1 | 같은 파일을 받아쓰기 모델 3종으로 → 답변 길이·침묵 비율·긴 침묵 같음 (SC-002) |
| US2 | 평가 모델 "빠름" → 결과의 모델 표시·소요 시간 변경, 새로 고침 후 선택 유지 |
| US2 | `curl -F llm_model=gpt-99 ...` → 400 `unknown_model` (SC-006) |
| US3 | 결과에서 "고품질로 다시 평가" → 받아쓰기 "재사용", 텍스트·지표·등급 동일, 피드백만 변경 (SC-003) |
