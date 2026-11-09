"""AI 서버에 분석 요청 보내기 (계약: core/schemas/ai.py)."""

import logging
from datetime import UTC, datetime

import httpx
from sqlalchemy.orm import Session

from core.config import get_settings
from core.db import get_engine
from core.models import Attempt, Profile, Question
from core.schemas import ai

log = logging.getLogger(__name__)

# 우리 한국어 유형 → AI QuestionType
_TYPE_MAP = {
    "자기소개": ai.QuestionType.self_intro,
    "묘사": ai.QuestionType.description,
    "루틴": ai.QuestionType.routine,
    "경험": ai.QuestionType.past_experience,
    "비교": ai.QuestionType.comparison,
    # ponytail: 돌발은 AI 계약에 없어 묘사로 보낸다. 팀원과 정하면 바꾼다
    "돌발": ai.QuestionType.description,
}
# 롤플레이 세트: 질문하기(1) → 문제 해결(2) → 관련 경험(3)
_ROLEPLAY_BY_ORDER = {
    1: ai.QuestionType.roleplay_ask,
    2: ai.QuestionType.roleplay_solve,
    3: ai.QuestionType.past_experience,
}


def ai_question_type(q: Question) -> ai.QuestionType:
    if q.type == "롤플레이":
        return _ROLEPLAY_BY_ORDER.get(q.set_order or 1, ai.QuestionType.roleplay_ask)
    return _TYPE_MAP[q.type]


def build_context(p: Profile | None) -> ai.AnalyzeContext:
    if p is None:  # 온보딩 전이면 기본값
        return ai.AnalyzeContext(self_level=4, target_level=ai.OpicLevel.IH)
    topics = p.survey_topics
    return ai.AnalyzeContext(
        self_level=p.self_level,
        target_level=ai.OpicLevel(p.target_level),
        survey=ai.Survey(
            job="학생" if "학생" in topics else None,
            residence="혼자 거주" if "혼자 거주" in topics else None,
            hobbies=[t for t in topics if t not in ("학생", "혼자 거주")],
        ),
    )


def build_request(a: Attempt, q: Question, p: Profile | None) -> ai.AnalyzeRequest:
    s = get_settings()
    return ai.AnalyzeRequest(
        job_id=a.id,
        attempt=a.attempt_no,
        audio=ai.AudioRef(
            bucket=s.s3_audio_bucket,
            key=a.s3_key,
            format=ai.AudioFormat.wav,
            duration_sec=a.duration_sec,
        ),
        question=ai.Question(id=q.id, text=q.text, type=ai_question_type(q)),
        context=build_context(p),
        callback_url=f"{s.callback_base_url}/api/v1/internal/ai/callback",
        requested_at=datetime.now(UTC),
    )


def request_analysis(attempt_id: str) -> None:
    """submit 응답을 보낸 뒤 백그라운드에서 실행된다. AI에 못 닿으면 attempt를 failed로."""
    s = get_settings()
    with Session(get_engine()) as db:
        a = db.get(Attempt, attempt_id)
        if a is None or a.status != "analyzing":
            return
        q = db.get(Question, a.question_id)
        body = build_request(a, q, db.get(Profile, a.user_id)).model_dump(mode="json")
        headers = {"X-API-Key": s.ai_api_key} if s.ai_api_key else {}
        try:
            res = httpx.post(f"{s.ai_base_url}/ai/analyze", json=body, headers=headers, timeout=10)
            res.raise_for_status()
        except httpx.HTTPError:
            log.exception("AI 분석 요청 실패: %s", attempt_id)
            a.status = "failed"
            a.error_code = "AI_UNREACHABLE"
            db.commit()
