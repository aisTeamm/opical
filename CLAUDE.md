# 오픽알 (OPIc 말하기 연습 웹앱)

OPIc 말하기 연습 웹앱. 매일 1문항을 녹음하면 AI가 분석하고, 연습한 날마다 둥지에 알이 하나 놓인다. 30개가 모이면 한 판이 찬다.
프론트와 백엔드는 다은이 혼자 만들고, AI 분석 서버는 팀원이 별도로 만든다 (이 레포에 없음).

## 기준 문서 (레포 밖)

- `오픽알 프론트·백엔드 개발 계획.md`: 스택, DB, API, 개발 순서
- **AI 계약은 [backend/core/schemas/ai.py](backend/core/schemas/ai.py)**: AI 팀원이 준 `ai_schemas.py` 원본 그대로다. 수정하지 않고(ruff에서도 제외), 바뀌면 팀원 파일로 통째로 교체한다.
- `opical_AI_연동_명세.md`: 흐름, 예외 처리, 문항 CSV 양식(8장)만 참고한다. 요청·결과 JSON 모양은 위 계약 파일이 우선이다.
- `opical_app_sage.html`: 화면 디자인 기준 (세이지 테마, 18개 화면)
- 코드 주석에 나오는 `docs/PRD.md`, `API.md`, `SCHEMA.md`, `UI_SPEC.md`는 옛 설계 문서이고 레포에 없다. 따르지 않는다.

## 현재 목표: 1차 발표 시연 (2026-11-11 경)

노트북 브라우저 화면으로 시연만 한다 (실사용자 없음). 시연 계정 이름은 '픽알'이다 (시연 초기화 스크립트가 `users.name`을 덮어쓴다).

**실제로 동작해야 하는 것** (화면: `/practice/run` → `/analyze/:id` → `/result/:id` → `/`)
1. 카카오 로그인 → 온보딩(처음 한 번: 목표 등급 → 시험일 → 배경 설문 3개 이상 → 자가 평가) → 홈
2. 오늘의 연습: 질문 듣기 → WAV 녹음 → S3 업로드 → 분석받기
3. 분석 대기 (2초마다 상태 조회) → 결과 화면 (요약, 고칠 점, 밑줄 팝업, 자세히 보기)
4. 홈으로 돌아오면 알 놓기 연출, 다이얼 (판 30칸)
5. 유형별 연습(`/practice/run?mode=type&type=묘사`) → 결과에서 같은 문항 다시 해보기(`mode=retry`, 하루 3번) → 3번째 뒤 "비슷한 문항으로"

**보는 화면만 (고정 데이터, `frontend/src/features/demo/data.ts`)**: 모의고사, 기록 탭의 모의고사 항목과 예상 수준 그래프. 기록 탭의 연습 목록은 실제 데이터(`GET /records`, 누르면 `/result/:id`). MY 내 공간과 판 펼쳐 보기는 실제 알 데이터(`GET /me/carton`)를 쓴다

**이번에 하지 않는 것**: 모의고사 실제 진행, 스터디 댓글, 문항 추천 규칙(최근 7일·난이도), 시간대 처리 (Asia/Seoul 고정), 60초 실패 처리와 다시 분석하기, 내 공간 단계 계산, 배포, 정리 작업, S3 수명 주기 규칙

## 스택

- 프론트 `frontend/`: React 18 + Vite + TypeScript, Tailwind v4, TanStack Query, zustand, react-router 7
- 백엔드 `backend/`: FastAPI, SQLAlchemy 2.0 + Alembic, Neon PostgreSQL (psycopg), boto3 (S3), httpx, uv
- 실행 환경: 전부 로컬. Vite가 `/api`를 `localhost:8000`으로 넘겨 주므로 같은 출처다 (CORS 설정 없음)
- AI 서버는 팀원 코드 `ai_part/`(같은 레포)를 노트북에서 `--port 8200`으로 띄운다. 그래서 터널이 필요 없다. 백엔드 `AI_BASE_URL`만 목업 AI(:8100)와 AI 서버(:8200) 사이에서 바꾼다
- 콜백 인증은 `X-AI-Callback-Token` 헤더. 백엔드 `.env`와 `ai_part/.env`의 `CALLBACK_TOKEN`을 같은 값으로 둔다
- `ai_part/.env`: OpenAI·Azure 키(팀원), `CALLBACK_TOKEN`, AWS 키는 백엔드와 같은 값, `AWS_ENDPOINT_URL` 줄은 지운다(옛 LocalStack). AI 서버는 `.env`의 AWS 키를 S3 접속에 쓴다(`core/config.py`·`server/jobs.py`, 11/9 수정). 비우면 boto3 기본 위치(`~/.aws/credentials`)를 찾는다

## 확정한 규칙

- **알은 제출 시점에 준다** (S3 업로드 완료 후 `POST /attempts/{id}/submit`). AI 결과를 기다리지 않는다. `eggs (user_id, local_date)`에 고유 제약을 걸고 `ON CONFLICT DO NOTHING`으로 넣는다. 제출한 뒤에는 "그만하기"가 없다. 분석 대기 화면에는 나가는 버튼이 없고(결과 화면까지 이어지게), 실패했거나 60초가 넘으면 "홈으로"만 보여 준다.
- `text_only` 결과도 알을 준다.
- **녹음은 WAV, 16kHz, 모노**로 고정한다 (MediaRecorder 기본 형식 사용 금지). 최대 3:00 자동 종료, 10초 미만이면 안내만 하고 막지 않는다.
- S3 경로는 `recordings/{user_id}/{attempt_id}.wav`이고, `attempt_id`(`att_...`)를 AI 요청의 `job_id`로, `attempts.attempt_no`를 `attempt`로 보낸다.
- **AI 결과(`AnalyzeResult`)는 백엔드에서 모양을 바꾸지 않고** 그대로 저장(`jsonb`)하고 그대로 프론트에 준다.
- 콜백(`CallbackPayload`, status `done`/`failed`)은 비밀 헤더 확인 → attempt 조회 → 이미 `done`/`canceled`면 무시 순서로 처리한다. 진행 단계 콜백은 없으므로 분석 대기 화면의 단계 표시는 시간에 맞춰 넘긴다.
- AI 계약에 맞추는 규칙: `context`에는 프로필의 자가 평가·목표 등급·배경 설문을 넣는다(프로필이 없으면 self_level 4, IH). 우리 한국어 유형을 AI의 `QuestionType`으로 바꿔 보낸다(돌발 처리는 아직 미정). "좋아요/보통/연습 필요" 등급은 지표 숫자로 우리가 계산한다. 문항마다 오는 `estimated_level`은 저장만 하고 화면에 보여 주지 않는다.
- attempt 상태 값: `uploading` → `analyzing` → `done` / `failed` / `canceled`
- 문항 데이터는 AI 명세 8장의 CSV 양식을 기준으로 한다. 유형은 한국어 7개(자기소개, 묘사, 루틴, 경험, 롤플레이, 돌발, 비교), 묶음은 `set_id`·`set_order`, 주제 이름은 짧은 이름(카페, 영화, …)을 쓴다. 문항 id는 바꾸지 않는다.
- 질문 음성은 시드할 때 TTS로 미리 만들어 `frontend/public/audio/questions/`에 두고, CSV의 `audio_file`에 파일 이름을 적는다. 파일이 없는 문항은 임시로 브라우저 `speechSynthesis`로 읽는다.
- 오늘의 연습 문항은 배경 설문에서 고른 주제의 문항을 순서대로 돌린다 (고른 주제에 문항이 없으면 전체). 순서는 사용자의 today attempt 개수 기준.
- 로그인: 프론트 → `GET /auth/kakao/start`(카카오로 이동) → 프론트 `/auth/kakao?code=` → `POST /auth/kakao` → 우리 JWT(7일, refresh 없음)를 localStorage에 둔다. 카카오 토큰은 저장하지 않는다. 다시 로그인해도 `users.name`은 덮어쓰지 않는다.
- 같은 문항은 하루 3번까지 (제출한 시도 기준, `POST /attempts`에서 409 `DAILY_LIMIT`). 다시 해보기 비교 한 줄은 AI 계약에 없어서, 오늘 같은 문항의 직전 시도(`previous`: 필러 수·고칠 곳 수)와 비교해 프론트가 만든다. 목업 AI는 시도마다 나아진 결과를 준다(2번째 필러 0, 3번째 고칠 곳 0).
- 오늘의 표현: `seed/expressions.csv`. 날짜로 하나를 고른다(모든 사용자 같음, `services/expressions.py`). "써 봤어요"는 AI 계약에 없어서, 결과 콜백 때 받아쓰기에 그날 표현 문구가 있는지 백엔드가 보고 `attempts.used_expression_id`에 남긴다. 표현 예문 음성은 `frontend/public/audio/expressions/{id}.m4a` (`python -m app.tts`).
- 시험: `exams`(시험일·목표·받은 등급). 온보딩 시험일도 여기 저장한다(프로필에는 없음). MY 시험 카드 4가지 상태는 `services/exams.py`의 `card_state` (지난 시험 결과 입력 → 다가오는 시험 → 최근 결과 → 없음), 화면은 `/me/exam`.
- 스터디: `studies`, `study_members`. 멤버별 이번 주 알(월요일~오늘)과 "오늘 인증"은 저장하지 않고 `eggs`로 계산한다(알이 놓이면 자동 인증). 주간 목표 달성(알 개수 ≥ 주간 목표)도 화면에서 계산한다. **녹음 답변은 스터디에 공유하지 않는다** (모르는 사람끼리 목소리를 듣는 부담, 개인정보) — 그래서 답변 공유 설정은 없앴다. 대신 응원 👏(`study_cheers`): 오늘 알을 놓은 다른 멤버에게 하루 한 번, 글 없이 누가 응원했는지만 남긴다. 시연용 가짜 멤버는 `provider=demo` 사용자로 `demo_reset`이 만든다(로그인 불가). `demo_reset`은 `provider=kakao` 사용자를 고른다.
- 녹음 관리(`/me/recordings`): 녹음은 S3에만 있고 기기에는 저장하지 않는다(녹음 직후 업로드 전까지 브라우저 메모리에만). 하나·전체 지우기는 S3 파일을 지우고 `attempts.audio_deleted_at`만 남긴다. 받아쓰기·피드백·기록·알은 남는다. S3 버킷의 버전 관리는 꺼 두어야 완전히 지워진다.
- MVP 테이블: `users`, `profiles`(온보딩 값, 행이 있으면 온보딩 완료), `exams`, `studies`, `study_members`, `questions`, `expressions`, `attempts`, `eggs`. 다른 테이블은 그 기능을 만들 때 추가한다.
- 화면 문구는 한국어 해요체로 쓰고, 죄책감을 주는 표현("못했어요", "부족해요")은 쓰지 않는다.

## 명령어

```bash
# 백엔드 (backend/)
cp .env.example .env                 # DATABASE_URL(Neon), JWT_SECRET, AWS 키 채우기
uv sync
uv run uvicorn app.main:app --reload --port 8000
uv run uvicorn mock_ai:app --port 8100   # 목업 AI (3초 뒤 프로토타입 예시 결과로 콜백)
# AI 서버 (ai_part/): cd ai_part && uv run uvicorn server.app:app --port 8200
uv run ruff check . && uv run ruff format --check . && uv run pytest
uv run alembic revision --autogenerate -m "..." && uv run alembic upgrade head
uv run python -m app.export_openapi  # API를 바꾸면 실행 → 프론트에서 npm run gen:api
uv run python -m app.tts             # 질문·표현 음성 중 없는 것만 macOS say로 만든다
uv run python -m app.seed            # seed/*.csv → questions, expressions (같은 id면 덮어씀)
uv run python -m app.demo_reset      # 시연 전: 이름 '픽알', 프로필·기록·알 지우고(→ 온보딩부터) 지난 알 77개 넣음

# 프론트 (frontend/)
npm ci
npm run dev                          # http://localhost:5173
npm run lint && npm run typecheck && npm run test
```

## 작업 방식

- 브랜치: `develop`에서 `feature/*`로 따서 작업한다. `main`은 PR로만 합친다.
- 비밀 값(.env, 키)은 절대 커밋하지 않는다.
