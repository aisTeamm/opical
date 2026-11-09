from datetime import date

from app.services.expressions import expression_of, used_in
from core.models import Expression


def test_used_in_ignores_case_punctuation_and_ellipsis() -> None:
    assert used_in("Well, let me see", "well let me see… There's a café near my school.")
    assert used_in(
        "I'm not really familiar with it, but", "Hmm, I'm not really familiar with it but okay"
    )
    assert used_in(
        "These days, I'm really into", "These days, I’m really into baking"
    )  # STT의 둥근 따옴표
    assert not used_in("After that", "Afterwards, I went home.")  # 단어 단위로만 찾는다
    assert not used_in("Well, let me see", "Let me see, well")


def test_expression_of_is_same_for_a_day() -> None:
    items = [Expression(id=f"expr_{i}") for i in range(3)]
    d = date(2026, 11, 11)
    assert expression_of(items, d) is expression_of(items, d)
    assert expression_of(items, d) is not expression_of(items, date(2026, 11, 12))
    assert expression_of([], d) is None
