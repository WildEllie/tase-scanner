"""
TASE market data via yahooquery.
Add tickers to TICKERS / INDEXES lists to expand coverage.
"""

from datetime import datetime, timedelta
from yahooquery import Ticker

# --- Add more tickers here as needed ---
TICKERS = [
    "LUMI.TA",  # Bank Leumi
]

INDEXES = [
    "TA35.TA",  # TA-35
]

_LOOKBACK = {
    "1h": timedelta(hours=1),
    "4h": timedelta(hours=4),
    "today": None,
    "1w": timedelta(weeks=1),
    "1m": timedelta(days=30),
}


def _build_item(
    sym: str, price_data: dict, change_ils: float, change_pct: float
) -> dict:
    name = price_data.get("shortName") or price_data.get("longName") or sym
    price = price_data.get("regularMarketPrice", 0)
    return {
        "name": name,
        "symbol": sym,
        "price": round(float(price), 4),
        "change_ils": round(change_ils, 4),
        "change_pct": round(change_pct * 100, 2)
        if abs(change_pct) < 1
        else round(change_pct, 2),
    }


def _history_change(sym: str, lookback: timedelta) -> tuple[float, float] | None:
    """Return (change_ils, change_pct) over the lookback window."""
    end = datetime.now()
    start = end - lookback - timedelta(days=3)  # extra buffer for weekends
    t = Ticker(sym)
    hist = t.history(start=start.strftime("%Y-%m-%d"), end=end.strftime("%Y-%m-%d"))
    if hist.empty or len(hist) < 2:
        return None
    closes = hist["close"].dropna()
    if len(closes) < 2:
        return None
    current = float(closes.iloc[-1])
    baseline = float(closes.iloc[0])
    if baseline == 0:
        return None
    delta = current - baseline
    pct = (delta / baseline) * 100
    return round(delta, 4), round(pct, 2)


def _intraday_change(sym: str, hours: int) -> tuple[float, float] | None:
    """Return (change_ils, change_pct) for the last N hours using 5m intraday data."""
    t = Ticker(sym)
    hist = t.history(period="1d", interval="5m")
    if hist.empty or len(hist) < 2:
        return None
    closes = hist["close"].dropna()
    if len(closes) < 2:
        return None
    current = float(closes.iloc[-1])
    cutoff = closes.index.get_level_values("date")[-1] - timedelta(hours=hours)
    past = closes[closes.index.get_level_values("date") <= cutoff]
    baseline = float(past.iloc[-1]) if not past.empty else float(closes.iloc[0])
    if baseline == 0:
        return None
    delta = current - baseline
    pct = (delta / baseline) * 100
    return round(delta, 4), round(pct, 2)


def _get_change(sym: str, period: str, price_data: dict) -> dict | None:
    if period == "today":
        change_ils = price_data.get("regularMarketChange", 0)
        change_pct_raw = price_data.get("regularMarketChangePercent", 0)
        # yahooquery returns this as a decimal (e.g. 0.019) or percent — normalise
        change_pct = change_pct_raw * 100 if abs(change_pct_raw) < 1 else change_pct_raw
        return _build_item(sym, price_data, float(change_ils), change_pct)

    if period in ("1h", "4h"):
        hours = int(period[0])
        result = _intraday_change(sym, hours)
    else:
        result = _history_change(sym, _LOOKBACK[period])

    if result is None:
        return None
    change_ils, change_pct = result
    return _build_item(sym, price_data, change_ils, change_pct)


def _fetch(symbols: list[str], period: str) -> list[dict]:
    t = Ticker(symbols)
    prices = t.price
    results = []
    for sym in symbols:
        price_data = prices.get(sym)
        if not isinstance(price_data, dict):
            continue
        item = _get_change(sym, period, price_data)
        if item:
            results.append(item)
    return sorted(results, key=lambda r: abs(r["change_pct"]), reverse=True)


def get_stocks_with_change(period: str) -> list[dict]:
    return _fetch(TICKERS, period)


def get_indexes_with_change(period: str) -> list[dict]:
    return _fetch(INDEXES, period)
