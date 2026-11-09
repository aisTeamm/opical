# ai_part

OpicAL AI 파트: 영어 말하기 음성 → 받아쓰기 → 지표 → **규칙 기반 예상 등급** → AI 피드백.
백엔드와는 공용 계약 [`ai_schemas.py`](ai_schemas.py)(schema_version 1)로 주고받는다.

- 기획: [001 데모·AI 서버](specs/001-demo-grading-web/), [002 Azure 비활성화·모델 전환](specs/002-openai-model-switch/)
- 원칙: [.specify/memory/constitution.md](.specify/memory/constitution.md) — 등급은 LLM이 매기지 않는다, 계약 파일은 단독 수정 금지

## 모델

- **기본은 OpenAI만 사용**한다. Azure 발음 평가는 `AZURE_ENABLED=true`일 때만 켜진다(기본 꺼짐 → 발음 점수 없음,
  등급의 발음 유창성 기준은 판정 불가로 빠짐).
- 후보 모델은 [`core/models.yaml`](core/models.yaml)에서 관리한다. 기본값은 `.env`의 `OPENAI_STT_MODEL`,
  `OPENAI_STT_FALLBACK_MODEL`, `OPENAI_FEEDBACK_MODEL`이며 목록 안에 있어야 한다.
- 데모 화면 상단 버튼으로 받아쓰기·평가 모델을 고른다. 서버는 OpenAI `/v1/models`로 계정에서 쓸 수 있는
  모델만 활성화하고(10분 캐시), 목록 밖 모델 요청은 거부한다.
- 답변 길이·침묵·머뭇거림은 음성 파일의 말소리 구간(VAD)에서 계산하므로 받아쓰기 모델을 바꿔도 같다.
  단어 수·필러는 받아쓴 텍스트에서 센다.
- 결과 화면의 "다른 평가 모델로 다시 평가"는 받아쓰기를 재사용(`stt_raw`)하고 평가만 다시 한다.

## 구조

| 경로 | 역할 | opical 이식 |
|---|---|---|
| `ai_schemas.py` | 백엔드 공용 계약 (수정 금지, ruff 제외) | 백엔드와 같은 원본 |
| `worker/analysis.py` | 분석 코어: 음성 → `CallbackPayload` | O |
| `worker/stt/` | OpenAI 받아쓰기(기본), Azure 발음 평가(설정), `stt_raw` 재사용 | O |
| `worker/metrics/` | 지표 순수 함수 (VAD·텍스트 → 계약 지표 + 등급용 내부 지표) | O |
| `core/models.yaml` | 모델 후보 목록 | O |
| `worker/llm/` | OpenAI 구조화 출력 평가 + 프롬프트 | O |
| `worker/audio.py` | 16kHz 모노 WAV 변환 (ffmpeg) | O |
| `core/grading/` | `rule_v1` 등급 계산 + `grade_rules.yaml` | O |
| `core/config.py` | 설정 (아래 추가 필드만 옮김) | 필드만 |
| `server/` | HTTP AI 서버: `POST /ai/analyze` → 202 → 콜백 | 배포 형태 결정 후 |
| `demo/` | 시연 웹 (`/`, `/demo/api/*`) | X |
| `scripts/` | CLI (`analyze_file`, `stt_demo`, `fake_callback`) | X |

`core/config.py` 추가 필드: `azure_speech_language`, `azure_enabled`, `openai_feedback_model`,
`openai_stt_model`, `openai_stt_fallback_model`, `stt_prompt`, `callback_token`, `analysis_timeout_sec`,
`llm_timeout_sec`, `enable_demo`, `long_pause_sec`, `filler_words`, `min_speech_sec`, `timing_source`, `vad_*`

## 준비

```
winget install astral-sh.uv
winget install Gyan.FFmpeg        # m4a·webm 등 변환용 (설치 후 터미널 새로 열기)
uv sync
cp .env.example .env              # OPENAI_API_KEY 입력 (Azure는 기본 꺼짐)
```

## 실행

```
uv run pytest                     # 단위 테스트 (키 불필요)
uv run pytest -m external         # 실제 Azure·OpenAI 호출 (키 필요)
uv run ruff check .

uv run uvicorn server.app:app --port 8000      # http://localhost:8000 데모 화면
uv run python -m scripts.analyze_file <음성> --question q1 [--stt-model gpt-4o-transcribe] [--llm-model gpt-5-nano]
uv run python -m scripts.model_spike <음성>    # 계정 사용 가능 모델 + 받아쓰기 모델 비교
uv run python -m scripts.stt_demo samples/sample_en.wav   # Azure 전용 (AZURE_SPEECH_KEY 필요)
```

### 샘플 결과 만들기 (시연 안전장치)

```
uv run python -m scripts.analyze_file <녹음> --question q3 --save-sample sample_ih --label "강한 답변"
# 등급 기준(yaml) 조정 후 STT 없이 재계산
uv run python -m scripts.analyze_file demo/samples/sample_ih.wav --question q3 \
    --from-raw demo/samples/sample_ih.json --no-llm
```

### AI 서버 로컬 확인

```
uv run python -m scripts.fake_callback --port 9000
curl -X POST localhost:8000/ai/analyze -H "Content-Type: application/json" -d @samples/request.json
```

S3는 opical의 LocalStack(`docker-compose`)을 쓴다. 콜백에는 `CALLBACK_TOKEN`이 `X-AI-Callback-Token` 헤더로 붙는다.
