from datetime import date

from pydantic import BaseModel


class HomeOut(BaseModel):
    egg_today: bool  # 오늘 알이 놓였는지
    egg_new: bool  # 오늘 알이 생긴 뒤 홈에 처음 들어왔는지 → 알 놓기 연출 한 번
    carton_count: int  # 지금 판에 놓인 알 (다이얼 30칸 중)
    carton_full: bool  # 오늘 놓인 알로 한 판이 다 찼는지


class EggOut(BaseModel):
    date: date
    stamp_level: str | None  # 모의고사 본 날의 예상 수준 도장


class ShelfCarton(BaseModel):
    first: date
    last: date


class CartonOut(BaseModel):
    eggs: list[EggOut]  # 지금 채우는 판 (최대 30개, 날짜 순)
    shelf: list[ShelfCarton]  # 다 차서 선반에 올라간 판들 (오래된 순)
