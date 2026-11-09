from pydantic import BaseModel


class HomeOut(BaseModel):
    egg_today: bool  # 오늘 알이 놓였는지
    egg_new: bool  # 오늘 알이 생긴 뒤 홈에 처음 들어왔는지 → 알 놓기 연출 한 번
    carton_count: int  # 지금 판에 놓인 알 (다이얼 30칸 중)
    carton_full: bool  # 오늘 놓인 알로 한 판이 다 찼는지
