"""목업 AI 서버 (개발용). AI 서버(ai_part)와 같은 계약(core/schemas/ai.py)으로 3초 뒤 콜백을 보낸다.
실행: uv run uvicorn mock_ai:app --port 8100
결과 내용은 프로토타입(opical_app_sage.html)의 예시 답변이라, 실제로 말한 내용과는 상관없다."""

import re
import time
from datetime import UTC, datetime

import httpx
from fastapi import BackgroundTasks, FastAPI

from app.routers.internal import CALLBACK_HEADER
from core.config import get_settings
from core.schemas import ai

app = FastAPI(title="mock AI")

FILLERS = {"um", "uh"}
# 문항 id → (답변, [(틀린 표현, 고친 표현, 설명)], 한 줄 요약). "..."은 3초 넘게 멈춘 곳
SAMPLES = {
    "desc_cafe_01": (
        "There's a small café near my school called Blue Door. um It has big windows "
        "and a lot of wood table. It's always quiet in the morning.",
        [
            (
                "a lot of wood table",
                "a lot of wooden tables",
                "재료는 wooden, 여러 개면 복수형이에요",
            )
        ],
        "카페의 모습을 차근차근 그려 냈어요.",
    ),
    "rout_cafe_01": (
        "I usually go there after class. First, I order an iced latte, and then I study "
        "for two hour. uh ... Sometimes I meet my friends there.",
        [("study for two hour", "study for two hours", "둘 이상은 복수형이에요")],
        "카페에서 보내는 하루 흐름을 순서대로 잘 설명했어요.",
    ),
    "exp_cafe_01": (
        "Last month, I lose my laptop charger at the café. um The staff kept it for me, "
        "so I was really thankful.",
        [("lose", "lost", "지난 일은 과거형이에요")],
        "경험을 시간 순서대로 풀어 갔어요.",
    ),
    "desc_travel_01": (
        "I like to go to Busan. um It has a beautiful beach and many delicious food.",
        [("many delicious food", "a lot of delicious food", "food는 셀 수 없는 명사예요")],
        "여행지의 모습을 잘 그려 냈어요.",
    ),
    "exp_travel_01": (
        "Last summer, I went to Busan with my friends. We swim at Haeundae. uh ... "
        "It was so much fun.",
        [("swim", "swam", "지난 일은 과거형이에요")],
        "여행 경험을 시간 순서대로 풀어 갔어요.",
    ),
    "cmp_travel_01": (
        "In the past, people use paper maps. Now we just use our phones.",
        [("use paper maps", "used paper maps", "과거 이야기는 과거형이에요")],
        "예전과 지금을 잘 나눠서 비교했어요.",
    ),
    "desc_gym_01": (
        "I go to a small gym near my house. um It have a lot of machines.",
        [("have", "has", "주어가 it이면 has예요")],
        "운동하는 곳의 모습을 차근차근 그려 냈어요.",
    ),
    "rout_gym_01": (
        "I usually work out three times a week. First, I am stretching for ten minutes.",
        [("am stretching", "stretch", "습관은 현재형이에요")],
        "운동 루틴을 순서대로 잘 설명했어요.",
    ),
    "exp_gym_01": (
        "Last winter, I hurt my ankle when I run. uh ... So I rested for a month.",
        [("run", "was running", "그때 하던 일은 과거진행형이에요")],
        "경험을 시간 순서대로 풀어 갔어요.",
    ),
    "intro_basic_01": (
        "Hi, I'm Daeun. I'm a university student. I live in Seoul since 2010.",
        [
            (
                "live in Seoul since 2010",
                "have lived in Seoul since 2010",
                "since와 함께면 현재완료예요",
            )
        ],
        "막힘없이 자기소개를 마쳤어요.",
    ),
    "intro_school_01": (
        "Hi, I'm Daeun. I'm a university student. um I study AI, and my classes are "
        "very difficult but fun.",
        [("very difficult", "really challenging", "very 대신 더 구체적인 표현을 써 보세요")],
        "학교생활 중심으로 자기소개를 잘 이어 갔어요.",
    ),
    "intro_hobby_01": (
        "Hi, I'm Daeun. I'm a university student. In my free time, I enjoy to watch movies.",
        [("enjoy to watch", "enjoy watching", "enjoy 뒤에는 -ing예요")],
        "취미를 넣어 자기소개를 마쳤어요.",
    ),
    "rout_music_01": (
        "I listen to music in the subway. uh ... Mostly K-pop.",
        [("in the subway", "on the subway", "교통수단은 on이에요")],
        "음악 듣는 습관을 잘 설명했어요.",
    ),
    "cmp_cafe_01": (
        "In the past, cafés were small. um Now they are more bigger.",
        [("more bigger", "much bigger", "비교급 앞에 more를 쓰지 않아요")],
        "예전과 지금을 잘 나눠서 비교했어요.",
    ),
    "cmp_phone_01": (
        "Phones today are more faster than before. uh ... And cameras are better.",
        [("more faster", "much faster", "비교급 앞에 more를 쓰지 않아요")],
        "예전과 지금을 잘 나눠서 비교했어요.",
    ),
    "rp_travel_01": (
        "Hi, I want to go to Jeju next month. um How much it costs for three days? "
        "uh ... Is breakfast included?",
        [("it costs", "does it cost", "의문문은 does + 주어 + 동사원형이에요")],
        "필요한 질문을 차근차근 이어 갔어요.",
    ),
    "rp_travel_02": (
        "Hi, I'm calling because my flight is canceled yesterday. um Can I take a later flight?",
        [("is canceled yesterday", "was canceled yesterday", "지난 일은 과거형이에요")],
        "상황을 설명하고 대안을 잘 제시했어요.",
    ),
    "rp_travel_03": (
        "Once, my train was delay for two hours. uh ... So I missed the concert.",
        [("was delay", "was delayed", "be 뒤에는 과거분사예요")],
        "계획대로 되지 않은 경험을 잘 풀어 갔어요.",
    ),
    "sur_recycle_01": (
        "In Korea, people separates trash very carefully. um There are bins for plastic and paper.",
        [("people separates", "people separate", "people은 복수예요")],
        "낯선 주제에도 끝까지 답했어요.",
    ),
    "sur_bank_01": (
        "I go to the bank when I need making a new card.",
        [("need making", "need to make", "need 뒤에는 to + 동사원형이에요")],
        "낯선 주제에도 끝까지 답했어요.",
    ),
    "sur_holiday_01": (
        "Chuseok is a big holiday. uh ... Families gets together and eat songpyeon.",
        [("Families gets", "Families get", "families는 복수예요")],
        "낯선 주제에도 끝까지 답했어요.",
    ),
}
DEFAULT = ("Well, let me see. um I think it was a really good day.", [], "끝까지 답했어요.")


def make_result(question_id: str, duration: float, attempt: int = 1) -> ai.AnalyzeResult:
    text, fixes, summary = SAMPLES.get(question_id, DEFAULT)
    # 다시 해보기를 시연할 수 있게 시도마다 나아진다: 2번째는 필러·멈춤 없이, 3번째는 문법도 고쳐서
    if attempt >= 2:
        text = " ".join(
            w for w in text.split() if w != "..." and w.strip(".,").lower() not in FILLERS
        )
    if attempt >= 3:
        for o, c, _ in fixes:
            text = text.replace(o, c)
        fixes = []
    words: list[ai.Word] = []
    t = 0.4
    for token in text.split():
        if token == "...":
            t += 3.2  # 3초 넘게 멈춤
            continue
        bare = re.sub(r"\W", "", token).lower()
        accuracy = None if bare in FILLERS else (55.0 if len(words) == 5 else 88.0)
        words.append(ai.Word(word=token, start=t, end=t + 0.3, accuracy=accuracy))
        t += 0.38
    n_fillers = sum(re.sub(r"\W", "", w.word).lower() in FILLERS for w in words)
    weaknesses = [f"{o} 대신 {c}로 말해 보세요. {why}." for o, c, why in fixes[:1]]
    if n_fillers:
        weaknesses.append("문장 사이에 um이 나왔어요. “Well, let me see…”로 시간을 벌어 보세요.")
    return ai.AnalyzeResult(
        transcript=ai.Transcript(text=text.replace(" ...", ""), words=words),
        metrics=ai.Metrics(
            duration_sec=duration or t,
            word_count=len(words) - n_fillers,
            wpm=118,
            pause_ratio=0.18,
            long_pause_count=text.count("..."),
            filler_count=n_fillers,
        ),
        pronunciation=ai.Pronunciation(accuracy=82, fluency=74, prosody=68),
        evaluation=ai.Evaluation(
            estimated_level=ai.OpicLevel.IM2,
            scores=ai.Scores(fluency=3, grammar=3, vocabulary=3, task_completion=4),
            summary=summary,
            strengths=["질문에 맞는 내용을 끝까지 이어 갔어요."],
            weaknesses=weaknesses,
        ),
        corrections=[
            ai.Correction(original=o, corrected=c, category="grammar", explanation=why)
            for o, c, why in fixes
        ],
        model_answer=ai.ModelAnswer(text="Well, let me see… " + text, level=ai.OpicLevel.IH),
    )


def send_callback(req: ai.AnalyzeRequest) -> None:
    started = datetime.now(UTC)
    time.sleep(3)
    payload = ai.CallbackPayload(
        job_id=req.job_id,
        attempt=req.attempt,
        status="done",
        result=make_result(req.question.id, req.audio.duration_sec or 0, req.attempt),
        meta=ai.ProcessingMeta(started_at=started, finished_at=datetime.now(UTC), llm_model="mock"),
    )
    httpx.post(
        str(req.callback_url),
        json=payload.model_dump(mode="json"),
        headers={CALLBACK_HEADER: get_settings().callback_token},
        timeout=10,
    )


@app.post("/ai/analyze", status_code=202, response_model=ai.AnalyzeAccepted)
def analyze(req: ai.AnalyzeRequest, background: BackgroundTasks) -> ai.AnalyzeAccepted:
    background.add_task(send_callback, req)
    return ai.AnalyzeAccepted(job_id=req.job_id)
