import re

_TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)?")


def tokenize(text: str) -> list[str]:
    """받아쓴 텍스트 → 소문자 단어 목록 (구두점·숫자 제외, it's 같은 축약은 한 단어)."""
    return _TOKEN.findall(text.lower())
