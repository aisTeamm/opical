from datetime import date

from app.services.exams import card_state
from core.models import Exam

TODAY = date(2026, 11, 9)


def exam(d: date, result: str | None = None) -> Exam:
    return Exam(exam_date=d, target_level="IH", result_level=result)


def test_card_states() -> None:
    assert card_state([], TODAY) == ("none", None)
    nxt = exam(date(2026, 11, 20))
    assert card_state([nxt], TODAY) == ("upcoming", nxt)
    past = exam(date(2026, 11, 1))
    assert card_state([nxt, past], TODAY) == ("needs_result", past)  # 지난 시험 결과부터
    past.result_level = "IM3"
    assert card_state([nxt, past], TODAY) == ("upcoming", nxt)
    assert card_state([past], TODAY) == ("has_result", past)
    assert card_state([exam(TODAY)], TODAY)[0] == "upcoming"  # 시험 당일은 아직 다가오는 시험
