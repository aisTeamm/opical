# ai_part

OpicAL AI 파트(STT · 지표 · 등급 · LLM 피드백)를 먼저 개발·검증하는 작업 공간.

## 옮기는 규칙

폴더 구조를 `opical/backend`와 똑같이 둔다. 검증이 끝난 파일은 같은 경로로 복사해 `opical`의 `AI` 브랜치에 커밋한다.

| ai_part | opical/backend | 비고 |
|---|---|---|
| `worker/**` | `worker/**` | 그대로 복사 |
| `core/config.py` | `core/config.py` | 추가한 필드만 옮긴다 |
| `tests/**` | `tests/**` | 그대로 복사 |
| `scripts/**` | — | 데모 전용, 옮기지 않는다 |
| `samples/**` | — | 테스트 음성, 옮기지 않는다 |

`core/config.py`의 추가 필드: `azure_speech_language`

## 실행

```
uv sync
cp .env.example .env   # AZURE_SPEECH_KEY 입력
uv run pytest
uv run python -m scripts.stt_demo samples/sample_en.wav
```

wav가 아닌 파일(m4a 등)은 ffmpeg가 있어야 한다.
