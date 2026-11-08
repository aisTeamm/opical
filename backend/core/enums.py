from enum import StrEnum


class Grade(StrEnum):
    NL = "NL"
    NM = "NM"
    NH = "NH"
    IL = "IL"
    IM1 = "IM1"
    IM2 = "IM2"
    IM3 = "IM3"
    IH = "IH"
    AL = "AL"

    @property
    def rank(self) -> int:
        return list(Grade).index(self)
