def moving_average_ttr(tokens: list[str], window: int) -> float:
    """창 크기 window의 이동 평균 TTR. 토큰 수가 창 이하이면 전체 TTR.
    기준값은 Settings.mattr_window."""
    if not tokens:
        return 0.0
    if len(tokens) <= window:
        return round(len(set(tokens)) / len(tokens), 4)
    ratios = [len(set(tokens[i : i + window])) / window for i in range(len(tokens) - window + 1)]
    return round(sum(ratios) / len(ratios), 4)
