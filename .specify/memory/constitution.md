<!--
Sync Impact Report
- Version change: (template) → 1.0.0
- Modified principles: 템플릿 자리표시자 5개 → 원칙 7개로 신규 정의
  I. 결정적 등급 판정 / II. 문법 오류 등급 제외 / III. STT 원본 재사용 /
  IV. 상태 계약 고정 / V. 설정 기반 순수 지표 / VI. 이식 가능한 구조 / VII. 비밀 키 격리
- Added sections: 기술 제약, 개발 흐름과 품질 게이트, Governance
- Removed sections: 없음
- Templates: plan/spec/tasks 템플릿은 런타임에 이 문서를 읽으므로 수정하지 않음 (✅ 확인)
- Deferred TODOs: 없음
-->

# OpicAL AI 파트 (ai_part) Constitution

## Core Principles

### I. 결정적 등급 판정 (NON-NEGOTIABLE)

- 예상 등급은 규칙(`rule_v1`, `core/grading/grade_rules.yaml`) 또는 학습 모델(`model_v1`)로만
  계산한다. LLM은 등급을 결정하거나 등급 계산의 입력을 만들지 MUST NOT.
- LLM은 항목별 평가 점수와 서술형 피드백만 담당하며, 그 출력은 화면 표시용이다.
- 같은 STT 결과와 같은 규칙 버전이면 등급은 항상 같아야 MUST.

근거: 등급은 사용자의 학습 판단 근거이므로 재현 가능해야 하고, LLM 출력은 호출마다 흔들린다.

### II. 문법 오류는 등급 입력에서 제외

- 문법 오류 수·비율은 등급 계산 입력에 넣지 MUST NOT. 피드백(교정 문장)에는 표시할 수 있다.

근거: STT 오인식이 문법 오류로 잡히는 비율이 높아 등급을 왜곡한다.

### III. STT 원본 재사용

- Azure 원본 응답(`azure_raw`)은 분석마다 보존한다.
- 재분석(`reuse_raw=True`)이고 `azure_raw`가 있으면 STT를 다시 호출하지 MUST NOT.
- 각 분석 단계는 멱등이어야 MUST (같은 메시지를 두 번 처리해도 결과가 같음).

근거: STT 호출은 비용·지연이 가장 크고, 지표·규칙 변경 시 재계산만 하면 된다.

### IV. 상태 계약 고정

- 분석 상태 값은 `pending_upload`, `queued`, `processing`, `succeeded`, `partial`, `failed`
  6개만 사용한다.
- Azure STT가 실패하면 `whisper-1` 예비 STT로 처리하고 상태는 `partial`(발음 점수 없음)이다.
- LLM 피드백만 실패한 경우에도 등급·지표가 있으면 `partial`로 결과를 돌려준다.

근거: 프론트·API·DB가 같은 상태 값을 공유한다 (opical `core/enums.py` JobStatus).

### V. 설정 기반 순수 지표

- 지표 기준값(머뭇거림 공백, MATTR 창 크기, 필러 목록, 등급 경계 등)은 하드코딩하지 않고
  `Settings` 또는 YAML에서 읽는다.
- 지표 함수(`worker/metrics/`)는 I/O 없는 순수 함수이며 단위 테스트를 MUST 갖는다.
- 외부 API(Azure·OpenAI)를 실제로 호출하는 테스트는 `@pytest.mark.external`로 분리하고
  기본 실행에서 제외한다.

근거: 기준값 보정이 잦고, 기본 테스트는 키 없이 CI에서 돌아야 한다.

### VI. 이식 가능한 구조

- `ai_part`의 폴더·모듈 경로는 `opical/backend`와 동일하게 유지한다
  (`worker/`, `core/`, `tests/`).
- 검증된 코드는 같은 경로로 복사해 opical `AI` 브랜치에 커밋한다.
- `scripts/`, `samples/`, `demo/`는 시연·검증 전용이며 이식 대상이 아니다.
  이식 대상 코드는 이 폴더들을 import 하지 MUST NOT.
- 의존성 버전 범위는 `opical/backend/pyproject.toml`과 맞춘다.

근거: 이식할 때 수정이 생기면 검증한 코드와 운영 코드가 달라진다.

### VII. 비밀 키 격리

- `.env`와 API 키는 커밋하지 MUST NOT.
- API 키는 서버 프로세스에서만 읽고, 브라우저·프론트엔드·API 응답에 노출하지 MUST NOT.
- 사용자 음성과 STT 텍스트는 로그에 전문을 남기지 않는다 (식별자·길이·단계만 기록).

근거: 음성은 개인정보이며 외부 전송(Azure·OpenAI)은 동의 범위 안에서만 이뤄진다.

## 기술 제약

- Python 3.12, `uv`로 의존성 관리, `ruff`(line-length 100)와 `pytest` 사용.
- STT: Azure Speech SDK 연속 인식 + 자유 발화 발음 평가, 언어 `en-US`, 입력은 16kHz 모노 WAV.
- LLM: OpenAI API, 모델 이름은 `Settings`로 지정하며 출력은 JSON 스키마로 강제한다.
- 문서(스펙·계획·작업)는 한국어로 작성한다.

## 개발 흐름과 품질 게이트

- 기능은 Spec Kit 흐름(specify → clarify → plan → tasks → implement)으로 진행하고,
  산출물은 `specs/<번호>-<이름>/`에 둔다.
- 머지 전 `uv run ruff check .`와 `uv run pytest`가 통과해야 MUST.
- opical로 이식할 때는 이식 파일 목록과 `core/config.py` 추가 필드를 PR 설명에 적는다.

## Governance

- 이 문서는 ai_part의 다른 관행보다 우선한다. opical 저장소의 "절대 규칙"과 충돌하면
  opical 규칙을 따르고 이 문서를 개정한다.
- 개정은 변경 이유와 영향 범위를 적은 커밋으로 하며, 버전은 유의적 버전을 따른다
  (원칙 삭제·재정의 MAJOR, 원칙 추가·확장 MINOR, 문구 수정 PATCH).
- `/speckit-plan`의 Constitution Check와 `/speckit-analyze`에서 원칙 준수를 확인한다.

**Version**: 1.0.0 | **Ratified**: 2026-11-08 | **Last Amended**: 2026-11-08
