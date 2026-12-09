import os
import re
from dataclasses import dataclass
from functools import lru_cache
import time
from typing import Callable

import requests
import yfinance as yf
import pandas as pd


FALLBACK_UNIVERSE = [
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "ITC.NS",
    "HDFCBANK.NS",
    "ICICIBANK.NS",
    "SBIN.NS",
    "BHARTIARTL.NS",
    "LT.NS",
    "AXISBANK.NS",
    "KOTAKBANK.NS",
    "MARUTI.NS",
    "HINDUNILVR.NS",
    "BAJFINANCE.NS",
    "SUNPHARMA.NS",
    "DRREDDY.NS",
]

FALLBACK_MARKET_ROWS = {
    "RELIANCE.NS": {"company": "Reliance Industries", "sector": "Energy", "current_price": 2850, "pe": 28, "market_cap": 19200000000000, "volume": 5500000, "from_52w_high": 0.92, "dma50": 2800},
    "TCS.NS": {"company": "Tata Consultancy Services", "sector": "Technology", "current_price": 3900, "pe": 31, "market_cap": 14100000000000, "volume": 1800000, "from_52w_high": 0.88, "dma50": 3850},
    "INFY.NS": {"company": "Infosys", "sector": "Technology", "current_price": 1500, "pe": 24, "market_cap": 6200000000000, "volume": 5200000, "from_52w_high": 0.82, "dma50": 1480},
    "ITC.NS": {"company": "ITC", "sector": "Consumer Defensive", "current_price": 440, "pe": 27, "market_cap": 5500000000000, "volume": 9000000, "from_52w_high": 0.86, "dma50": 430},
    "HDFCBANK.NS": {"company": "HDFC Bank", "sector": "Financial Services", "current_price": 1650, "pe": 19, "market_cap": 12500000000000, "volume": 12000000, "from_52w_high": 0.91, "dma50": 1620},
    "ICICIBANK.NS": {"company": "ICICI Bank", "sector": "Financial Services", "current_price": 1120, "pe": 18, "market_cap": 7900000000000, "volume": 15000000, "from_52w_high": 0.93, "dma50": 1090},
    "SBIN.NS": {"company": "State Bank of India", "sector": "Financial Services", "current_price": 780, "pe": 11, "market_cap": 7000000000000, "volume": 17000000, "from_52w_high": 0.89, "dma50": 760},
    "BHARTIARTL.NS": {"company": "Bharti Airtel", "sector": "Communication Services", "current_price": 1320, "pe": 72, "market_cap": 7900000000000, "volume": 4200000, "from_52w_high": 0.95, "dma50": 1280},
    "LT.NS": {"company": "Larsen & Toubro", "sector": "Industrials", "current_price": 3500, "pe": 34, "market_cap": 4800000000000, "volume": 1800000, "from_52w_high": 0.90, "dma50": 3420},
    "AXISBANK.NS": {"company": "Axis Bank", "sector": "Financial Services", "current_price": 1080, "pe": 13, "market_cap": 3350000000000, "volume": 8500000, "from_52w_high": 0.87, "dma50": 1060},
    "KOTAKBANK.NS": {"company": "Kotak Mahindra Bank", "sector": "Financial Services", "current_price": 1750, "pe": 20, "market_cap": 3500000000000, "volume": 4000000, "from_52w_high": 0.84, "dma50": 1720},
    "MARUTI.NS": {"company": "Maruti Suzuki India", "sector": "Consumer Cyclical", "current_price": 12100, "pe": 27, "market_cap": 3800000000000, "volume": 500000, "from_52w_high": 0.91, "dma50": 11800},
    "HINDUNILVR.NS": {"company": "Hindustan Unilever", "sector": "Consumer Defensive", "current_price": 2450, "pe": 55, "market_cap": 5750000000000, "volume": 1600000, "from_52w_high": 0.82, "dma50": 2400},
    "BAJFINANCE.NS": {"company": "Bajaj Finance", "sector": "Financial Services", "current_price": 7100, "pe": 30, "market_cap": 4400000000000, "volume": 1200000, "from_52w_high": 0.86, "dma50": 6900},
    "SUNPHARMA.NS": {"company": "Sun Pharmaceutical Industries", "sector": "Healthcare", "current_price": 1500, "pe": 35, "market_cap": 3600000000000, "volume": 2800000, "from_52w_high": 0.90, "dma50": 1460},
    "DRREDDY.NS": {"company": "Dr. Reddy's Laboratories", "sector": "Healthcare", "current_price": 6200, "pe": 19, "market_cap": 1040000000000, "volume": 450000, "from_52w_high": 0.88, "dma50": 6100},
}

NSE_INDEXES = [
    "NIFTY 50",
    "NIFTY NEXT 50",
    "NIFTY MIDCAP 100",
    "NIFTY SMALLCAP 100",
    "NIFTY BANK",
    "NIFTY FINANCIAL SERVICES",
    "NIFTY IT",
    "NIFTY PHARMA",
    "NIFTY AUTO",
    "NIFTY FMCG",
    "NIFTY METAL",
]
MAX_DYNAMIC_UNIVERSE = 260
DEFAULT_SCREENER_UNIVERSE_LIMIT = 8
UNIVERSE_CACHE_TTL_SEC = 6 * 60 * 60
SCREENER_ROW_CACHE_TTL_SEC = 10
_UNIVERSE_CACHE = {"symbols": None, "ts": 0.0}
_SCREENER_ROW_CACHE = {"rows": None, "symbols": None, "provider": None, "ts": 0.0}

FIELD_ALIASES = {
    "market capitalization": "market_cap",
    "market cap": "market_cap",
    "current price": "current_price",
    "price to earning": "pe",
    "price to earnings": "pe",
    "p/e": "pe",
    "volume": "volume",
    "from 52w high": "from_52w_high",
    "from 52 week high": "from_52w_high",
    "dma 50": "dma50",
    "sector": "sector",
    "current price > dma 50": "current_gt_dma50",
}


@dataclass
class Row:
    symbol: str
    company: str
    sector: str | None
    current_price: float | None
    pe: float | None
    market_cap: float | None
    volume: float | None
    from_52w_high: float | None
    dma50: float | None
    change_pct: float | None = None
    data_source: str = "live"

    def as_dict(self):
        return {
            "symbol": self.symbol,
            "company": self.company,
            "sector": self.sector,
            "current_price": self.current_price,
            "pe": self.pe,
            "market_cap": self.market_cap,
            "volume": self.volume,
            "from_52w_high": self.from_52w_high,
            "dma50": self.dma50,
            "change_pct": self.change_pct,
            "data_source": self.data_source,
        }


def _to_float(v):
    try:
        if v is None:
            return None
        return float(v)
    except Exception:
        return None


def _screener_provider():
    if os.getenv("SCREENER_TWELVEDATA_API_KEY"):
        return "twelvedata"
    return "yfinance"


def _screener_universe_limit() -> int:
    raw = (os.getenv("SCREENER_UNIVERSE_LIMIT") or "").strip()
    try:
        value = int(raw) if raw else DEFAULT_SCREENER_UNIVERSE_LIMIT
    except Exception:
        value = DEFAULT_SCREENER_UNIVERSE_LIMIT
    return max(1, min(value, MAX_DYNAMIC_UNIVERSE))


def _nse_session() -> requests.Session:
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json,text/plain,*/*",
            "Referer": "https://www.nseindia.com/",
        }
    )
    return s


def _fetch_nse_index_symbols(index_name: str) -> list[str]:
    s = _nse_session()
    # Prime cookies
    try:
        s.get("https://www.nseindia.com/", timeout=8)
    except Exception:
        pass
    resp = s.get(
        "https://www.nseindia.com/api/equity-stockIndices",
        params={"index": index_name},
        timeout=12,
    )
    resp.raise_for_status()
    payload = resp.json() or {}
    out = []
    for row in payload.get("data", []):
        sym = (row.get("symbol") or "").strip().upper()
        if not sym:
            continue
        if sym.endswith(".NS"):
            out.append(sym)
        elif "." not in sym and "-" not in sym:
            out.append(f"{sym}.NS")
    return out


def get_dynamic_universe() -> list[str]:
    now = time.time()
    cached = _UNIVERSE_CACHE.get("symbols")
    ts = float(_UNIVERSE_CACHE.get("ts") or 0.0)
    if cached and (now - ts) < UNIVERSE_CACHE_TTL_SEC:
        return list(cached)

    symbols = []
    seen = set()
    try:
        for idx_name in NSE_INDEXES:
            for sym in _fetch_nse_index_symbols(idx_name):
                if sym in seen:
                    continue
                seen.add(sym)
                symbols.append(sym)
                if len(symbols) >= MAX_DYNAMIC_UNIVERSE:
                    break
            if len(symbols) >= MAX_DYNAMIC_UNIVERSE:
                break
    except Exception:
        symbols = []

    if not symbols:
        symbols = list(FALLBACK_UNIVERSE)

    _UNIVERSE_CACHE["symbols"] = list(symbols)
    _UNIVERSE_CACHE["ts"] = now
    return symbols


def _fallback_row(symbol: str):
    data = FALLBACK_MARKET_ROWS.get(symbol)
    if not data:
        return None
    return Row(symbol=symbol, data_source="fallback", **data)


def _metadata_for_symbol(symbol: str):
    data = FALLBACK_MARKET_ROWS.get(symbol, {})
    return {
        "company": data.get("company") or symbol,
        "sector": data.get("sector"),
        "pe": data.get("pe"),
        "market_cap": data.get("market_cap"),
    }


def _split_symbol_exchange(symbol: str) -> tuple[str, str | None]:
    sym = (symbol or "").strip().upper()
    if sym.endswith(".NS"):
        return sym[:-3], "NSE"
    if sym.endswith(".BO"):
        return sym[:-3], "BSE"
    return sym, None


def _series_for_symbol(df, symbol: str):
    if df is None or df.empty:
        return None
    try:
        if hasattr(df.columns, "nlevels") and df.columns.nlevels > 1:
            if symbol in df.columns.get_level_values(0):
                return df[symbol].dropna(how="all")
            return None
        return df.dropna(how="all")
    except Exception:
        return None


def _fetch_chart_rows_bulk(symbols: list[str]) -> dict[str, Row]:
    """
    Fetches rows for multiple symbols using yfinance.
    We fetch individually rather than using yf.download because it is much more
    reliable for mixed symbol lists (NSE, US, etc.) and handles errors per-ticker.
    """
    if not symbols:
        return {}
    
    rows = {}
    for symbol in symbols:
        try:
            # Basic normalization
            s_clean = symbol.strip().upper()
            if not s_clean.endswith(".NS") and not s_clean.endswith(".BO") and "." not in s_clean:
                s_clean = f"{s_clean}.NS" # Default to NSE for Indian stocks
            
            ticker = yf.Ticker(s_clean)
            # Fetch 6 months to support DMA 50 and 52W High (technically 26 weeks)
            df = ticker.history(period="6mo", interval="1d")
            if df.empty:
                continue
            
            # Clean up the dataframe
            df = df.dropna(subset=["Close"])
            if df.empty:
                continue

            row = _row_from_chart(s_clean, df)
            if row:
                rows[s_clean] = row
        except Exception:
            continue
    return rows


def _row_from_chart(symbol: str, df: pd.DataFrame):
    """
    Constructs a Row object from a yfinance history DataFrame.
    """
    if df is None or df.empty or len(df) < 1:
        return None
    
    # Current (last) row
    last_row = df.iloc[-1]
    px = _to_float(last_row["Close"])
    if px is None:
        return None
        
    volume = _to_float(last_row["Volume"])

    # Calculate change % against previous close
    change_pct = None
    if len(df) >= 2:
        prev_close = _to_float(df.iloc[-2]["Close"])
        if prev_close and prev_close > 0:
            change_pct = round(((px - prev_close) / prev_close) * 100, 2)

    # 52W High (calculated from the 6mo period we fetched)
    high_val = _to_float(df["High"].max())
    from_high = None if (px is None or not high_val) else round(px / high_val, 4)

    # DMA 50 requires 50 days of data
    dma50 = None
    if len(df) >= 50:
        dma50 = _to_float(df["Close"].tail(50).mean())

    meta = _metadata_for_symbol(symbol)
    return Row(
        symbol=symbol,
        company=meta["company"],
        sector=meta["sector"],
        current_price=px,
        pe=_to_float(meta["pe"]),
        market_cap=_to_float(meta["market_cap"]),
        volume=volume,
        from_52w_high=from_high,
        dma50=dma50,
        change_pct=change_pct,
        data_source="live-chart",
    )


def _fetch_twelvedata_rows(symbols: list[str]) -> tuple[dict[str, Row], str | None]:
    api_key = (os.getenv("SCREENER_TWELVEDATA_API_KEY") or "").strip()
    if not api_key or not symbols:
        return {}, "API key not configured."

    base_url = os.getenv("SCREENER_TWELVEDATA_URL", "https://api.twelvedata.com/quote").strip()
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})
    
    # Twelve Data batch request (max 8 symbols on free plan, which matches our limit)
    # Joining symbols with commas for batch fetching
    bare_symbols = []
    sym_map = {}
    for s in symbols:
        bare, _ = _split_symbol_exchange(s)
        bare_symbols.append(bare)
        sym_map[bare] = s

    params = {
        "symbol": ",".join(bare_symbols),
        "apikey": api_key,
        "format": "JSON",
    }
    
    try:
        resp = session.get(base_url, params=params, timeout=12)
        resp.raise_for_status()
        payload = resp.json() or {}
    except Exception as exc:
        return {}, f"Request failed: {str(exc)}"

    # Batch response is a dict of symbol keys, or a single dict if only 1 symbol
    if len(symbols) == 1:
        data_dict = {bare_symbols[0]: payload}
    else:
        data_dict = payload

    rows = {}
    last_error = None

    for bare, data in data_dict.items():
        symbol = sym_map.get(bare, bare)
        status = str(data.get("status") or "").lower()
        if status == "error":
            last_error = data.get("message") or f"Error for {bare}"
            continue

        current_price = _to_float(data.get("close")) or _to_float(data.get("price"))
        fifty_two_week = data.get("fifty_two_week") or {}
        week_high = _to_float(fifty_two_week.get("high"))
        from_high = None if (current_price is None or not week_high) else round(current_price / week_high, 4)
        meta = _metadata_for_symbol(symbol)
        change_pct = _to_float(data.get("percent_change"))
        
        rows[symbol] = Row(
            symbol=symbol,
            company=data.get("name") or meta["company"] or symbol,
            sector=meta["sector"],
            current_price=current_price,
            pe=_to_float(meta["pe"]),
            market_cap=_to_float(meta["market_cap"]),
            volume=_to_float(data.get("volume")) or _to_float(data.get("average_volume")),
            from_52w_high=from_high,
            dma50=None,
            change_pct=change_pct,
            data_source="twelvedata",
        )
    
    return rows, last_error if not rows else None


def _rows_for_universe(universe: list[str], provider: str = None) -> tuple[dict[str, Row], bool, str | None]:
    now = time.time()
    cached_rows = _SCREENER_ROW_CACHE.get("rows")
    cached_symbols = _SCREENER_ROW_CACHE.get("symbols")
    cached_provider = _SCREENER_ROW_CACHE.get("provider")
    ts = float(_SCREENER_ROW_CACHE.get("ts") or 0.0)
    symbols_key = tuple(universe)
    if not provider:
        provider = _screener_provider()

    if cached_rows is not None and cached_symbols == symbols_key and cached_provider == provider and (now - ts) < SCREENER_ROW_CACHE_TTL_SEC:
        return dict(cached_rows), True, _SCREENER_ROW_CACHE.get("error")

    td_error = None
    rows = {}
    if provider == "twelvedata":
        rows, td_error = _fetch_twelvedata_rows(universe)
        # If some symbols failed in Twelve Data, try yfinance for them
        missing = [s for s in universe if s not in rows]
        if missing:
            yf_rows = _fetch_chart_rows_bulk(missing)
            rows.update(yf_rows)
    else:
        rows = _fetch_chart_rows_bulk(universe)

    # Final fallback to static/cached data for anything still missing
    for symbol in universe:
        if symbol not in rows:
            fallback = _fallback_row(symbol)
            if fallback is not None:
                rows[symbol] = fallback

    _SCREENER_ROW_CACHE["rows"] = dict(rows)
    _SCREENER_ROW_CACHE["symbols"] = symbols_key
    _SCREENER_ROW_CACHE["provider"] = provider
    _SCREENER_ROW_CACHE["ts"] = now
    _SCREENER_ROW_CACHE["error"] = td_error
    return rows, False, td_error


def _fetch_live_row(symbol: str):
    t = yf.Ticker(symbol)
    info = t.info or {}
    fast = getattr(t, "fast_info", None) or {}
    px = _to_float(fast.get("lastPrice")) or _to_float(info.get("currentPrice"))
    if px is None:
        hist = t.history(period="5d", interval="1d")
        if not hist.empty:
            px = _to_float(hist["Close"].iloc[-1])

    h52 = _to_float(info.get("fiftyTwoWeekHigh"))
    from_52 = None if (px is None or not h52) else round(px / h52, 4)

    dma50 = None
    hist_6m = t.history(period="6mo", interval="1d")
    if len(hist_6m.index) >= 50:
        dma50 = _to_float(hist_6m["Close"].tail(50).mean())

    return Row(
        symbol=symbol,
        company=info.get("shortName") or info.get("longName") or symbol,
        sector=info.get("sector"),
        current_price=px,
        pe=_to_float(info.get("trailingPE")),
        market_cap=_to_float(info.get("marketCap")),
        volume=_to_float(info.get("volume")) or _to_float(fast.get("lastVolume")),
        from_52w_high=from_52,
        dma50=dma50,
    )


def _fetch_row(symbol: str):
    try:
        return _fetch_live_row(symbol)
    except Exception:
        fallback = _fallback_row(symbol)
        if fallback is not None:
            return fallback
        raise


@lru_cache(maxsize=1024)
def _fetch_row_cached(symbol: str):
    return _fetch_row(symbol)


def _compare(a: float | None, op: str, b: float):
    if a is None:
        return False
    if op == ">":
        return a > b
    if op == "<":
        return a < b
    if op == ">=":
        return a >= b
    if op == "<=":
        return a <= b
    if op == "=":
        return abs(a - b) < 1e-9
    return False


def _compare_text(a: str | None, op: str, b: str):
    if a is None:
        return False
    av = str(a).strip().lower()
    bv = str(b).strip().lower()
    if not bv:
        return False
    if op == "=":
        return av == bv
    if op == "contains":
        return bv in av
    return False


def _condition_from_line(line: str) -> Callable[[Row], bool] | None:
    normalized = " ".join(line.lower().strip().split())
    if not normalized:
        return None
    if normalized in {"and", "or"}:
        return None

    # Special case: current price > dma 50
    if "current price" in normalized and "dma 50" in normalized:
        m = re.search(r"current price\s*(>=|<=|>|<|=)\s*dma 50", normalized)
        if m:
            op = m.group(1)

            def f(row: Row):
                if row.current_price is None or row.dma50 is None:
                    return False
                return _compare(row.current_price, op, row.dma50)

            return f

    m = re.search(r"(.+?)\s*(>=|<=|>|<|=)\s*([0-9.]+)$", normalized)
    if m:
        lhs = m.group(1).strip()
        op = m.group(2)
        rhs = float(m.group(3))
        field = FIELD_ALIASES.get(lhs)
        if not field:
            return None

        def fn(row: Row):
            return _compare(getattr(row, field, None), op, rhs)

        return fn

    # Text conditions: Sector = Banking, Sector contains bank
    m_txt = re.search(r"(.+?)\s*(=|contains)\s*['\"]?(.+?)['\"]?$", normalized)
    if not m_txt:
        return None
    lhs = m_txt.group(1).strip()
    op = m_txt.group(2).strip()
    rhs_text = m_txt.group(3).strip()
    field = FIELD_ALIASES.get(lhs)
    if field != "sector":
        return None

    def fn_text(row: Row):
        return _compare_text(getattr(row, field, None), op, rhs_text)

    return fn_text


def run_screener(query_text: str, provider: str = None):
    universe = get_dynamic_universe()[:_screener_universe_limit()]
    if not provider:
        provider = _screener_provider()
    parts = re.split(r"\n|AND|and", query_text or "")
    conditions = [c for c in (_condition_from_line(p) for p in parts) if c is not None]

    rows = []
    scanned = 0
    failures = 0
    fallback_rows = 0
    live_rows, cache_hit, td_error = _rows_for_universe(universe, provider=provider)
    for sym in universe:
        scanned += 1
        row = live_rows.get(sym)
        if row is None:
            failures += 1
            continue
        if row.data_source == "fallback":
            fallback_rows += 1
        if all(cond(row) for cond in conditions):
            rows.append(row.as_dict())
    return {
        "rows": rows,
        "meta": {
            "scanned": scanned,
            "total": len(universe),
            "failures": failures,
            "fallback_rows": fallback_rows,
            "cache_hit": cache_hit,
            "provider": provider,
            "provider_strict_live": provider == "twelvedata",
            "twelvedata_error": td_error,
        },
    }


@lru_cache(maxsize=1)
def get_available_sectors():
    sectors = {
        str(row.get("sector")).strip()
        for row in FALLBACK_MARKET_ROWS.values()
        if row.get("sector")
    }
    return sorted(sectors)
