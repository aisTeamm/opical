# ai_part

OpicAL AI 파트: 영어 말하기 음성 → 받아쓰기·발음 평가 → 지표 → **규칙 기반 예상 등급** → AI 피드백.
백엔드와는 공용 계약 [`ai_schemas.py`](ai_schemas.py)(schema_version 1)로 주고받는다.

- 기획: [specs/001-demo-grading-web/](specs/001-demo-grading-web/) (spec · plan · data-model · contracts · tasks)
- 원칙: [.specify/memory/constitution.md](.specify/memory/constitution.md) — 등급은 LLM이 매기지 않는다, 계약 파일은 단독 수정 금지

## 구조

| 경로 | 역할 | opical 이식 |
|---|---|---|
| `ai_schemas.py` | 백엔드 공용 계약 (수정 금지, ruff 제외) | 백엔드와 같은 원본 |
| `worker/analysis.py` | 분석 코어: 음성 → `CallbackPayload` | O |
| `worker/stt/` | Azure 발음 평가(주), whisper(예비) | O |
| `worker/metrics/` | 지표 순수 함수 (계약 지표 + 등급용 내부 지표) | O |
| `worker/llm/` | OpenAI 구조화 출력 평가 + 프롬프트 | O |
| `worker/audio.py` | 16kHz 모노 WAV 변환 (ffmpeg) | O |
| `core/grading/` | `rule_v1` 등급 계산 + `grade_rules.yaml` | O |
| `core/config.py` | 설정 (아래 추가 필드만 옮김) | 필드만 |
| `server/` | HTTP AI 서버: `POST /ai/analyze` → 202 → 콜백 | 배포 형태 결정 후 |
| `demo/` | 시연 웹 (`/`, `/demo/api/*`) | X |
| `scripts/` | CLI (`analyze_file`, `stt_demo`, `fake_callback`) | X |

`core/config.py` 추가 필드: `azure_speech_language`, `openai_feedback_model`, `openai_stt_model`,
`callback_token`, `analysis_timeout_sec`, `llm_timeout_sec`, `enable_demo`, `long_pause_sec`,
`filler_words`, `min_speech_sec`

## 준비

```
winget install astral-sh.uv
winget install Gyan.FFmpeg        # m4a·webm 등 변환용 (설치 후 터미널 새로 열기)
uv sync
cp .env.example .env              # AZURE_SPEECH_KEY, OPENAI_API_KEY 입력
```

## 실행

```
uv run pytest                     # 단위 테스트 (키 불필요)
uv run pytest -m external         # 실제 Azure·OpenAI 호출 (키 필요)
uv run ruff check .

uv run uvicorn server.app:app --port 8000      # http://localhost:8000 데모 화면
uv run python -m scripts.analyze_file <음성> --question q1
uv run python -m scripts.stt_demo samples/sample_en.wav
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
