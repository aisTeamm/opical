from pydantic import BaseModel


class QuestionOut(BaseModel):
    id: str
    type: str
    topic: str
    text: str
    audio_url: str | None  # 없으면 프론트가 브라우저 음성으로 읽는다
