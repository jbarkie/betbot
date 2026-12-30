import re
from typing import Optional


def _implied_probability(moneyline: Optional[str]) -> Optional[float]:
    # The odds cache stores signed American prices, or a missing-price sentinel.
    if not isinstance(moneyline, str) or not re.fullmatch(r"[+-][1-9][0-9]{2,5}", moneyline or ""):
        return None
    price = int(moneyline)
    return 100 / (price + 100) if price > 0 else -price / (100 - price)


def home_probability(home: str, away: str) -> Optional[float]:
    """Remove the two-way overround by proportional normalization."""
    h, a = _implied_probability(home), _implied_probability(away)
    if h is None or a is None:
        return None
    return h / (h + a)
