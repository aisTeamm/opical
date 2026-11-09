from datetime import date, datetime

from pydantic import BaseModel


class RecordItem(BaseModel):
    """기록 목록 한 줄 = 분석이 끝난 연습 한 번"""

    attempt_id: str  # 누르면 /result/{attempt_id}
    mode: str  # today | type | retry
    local_date: date
    created_at: datetime
    question_type: str
    question_topic: str
    attempt_no: int  # 오늘 이 문항 몇 번째 시도인지
    note: str  # 한 줄 메모: 첫 번째 고칠 점, 없으면 요약
