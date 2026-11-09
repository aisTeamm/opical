from datetime import date

from pydantic import BaseModel


class ExpressionOut(BaseModel):
    id: str
    type: str
    text: str
    meaning: str
    example: str
    audio_url: str  # 예문 음성 (frontend/public/audio/expressions/)


class ExpressionDay(ExpressionOut):
    date: date  # 이 표현이 오늘의 표현이었던 날
    used: bool  # 그날 이후 답변에서 써 봤는지
