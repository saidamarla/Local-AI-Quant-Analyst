import logging
import threading
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import requests

logger = logging.getLogger("market_data")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)

DEFAULT_TIMEOUT = 10
MAX_RETRIES = 3
CACHE_TTL = 60

_session = requests.Session()
_session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
})

_cache: Dict[str, Dict[str, Any]] = {}
_cache_lock = threading.Lock()


def _cache_get(key: str) -> Optional[Any]:
    with _cache_lock:
        entry = _cache.get(key)
        if entry and entry["expires_at"] > time.time():
            return entry["value"]
        _cache.pop(key, None)
    return None


def _cache_set(key: str, value: Any, ttl: int = CACHE_TTL) -> None:
    with _cache_lock:
        _cache[key] = {"value": value, "expires_at": time.time() + ttl}


def _retry_request(url: str, params: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, timeout: int = DEFAULT_TIMEOUT) -> requests.Response:
    combined_headers = _session.headers.copy()
    if headers:
        combined_headers.update(headers)

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = _session.get(url, params=params, headers=combined_headers, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            logger.warning("Request failed (%s): %s", attempt, exc)
            if attempt == MAX_RETRIES:
                raise
            time.sleep(0.5 * attempt)


def _parse_date(value: str) -> str:
    try:
        dt = parsedate_to_datetime(value)
        return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except Exception:
        return _now_iso()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _number(value: Any) -> float:
    if value in (None, ""):
        return 0
    if isinstance(value, (int, float)):
        return value
    try:
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return 0


def _empty_stock_price(symbol: str) -> Dict[str, Any]:
    return {
        "symbol": symbol,
        "price": None,
        "open": None,
        "high": None,
        "low": None,
        "volume": None,
        "timestamp": _now_iso(),
    }


def _parse_source(url: str) -> str:
    try:
        return urlparse(url).hostname or "news"
    except Exception:
        return "news"


def getStockPrice(symbol: str) -> Dict[str, Any]:
    symbol = symbol.strip().upper()
    if not symbol:
        return _empty_stock_price("")

    cache_key = f"stock_price:{symbol}"
    cached = _cache_get(cache_key)
    if cached:
        return cached

    yahoo_symbol = symbol if symbol.endswith(".NS") else f"{symbol}.NS"
    try:
        try:
            response = _retry_request(
                "https://query1.finance.yahoo.com/v7/finance/quote",
                params={"symbols": yahoo_symbol},
            )
            payload = response.json()
            quote = payload.get("quoteResponse", {}).get("result", [])
            if not quote:
                raise ValueError("Yahoo Finance returned no quote data")
            quote = quote[0]

            result = {
                "symbol": symbol,
                "price": quote.get("regularMarketPrice"),
                "open": quote.get("regularMarketOpen"),
                "high": quote.get("regularMarketDayHigh"),
                "low": quote.get("regularMarketDayLow"),
                "volume": quote.get("regularMarketVolume"),
                "change_pct": round(quote.get("regularMarketChangePercent", 0), 2),
                "timestamp": datetime.fromtimestamp(
                    quote.get("regularMarketTime", time.time()),
                    tz=timezone.utc,
                ).isoformat().replace("+00:00", "Z"),
            }
        except Exception as quote_exc:
            logger.warning("Yahoo quote endpoint failed for %s, using chart fallback: %s", symbol, quote_exc)
            response = _retry_request(
                f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}",
                params={"range": "1d", "interval": "1m"},
            )
            payload = response.json()
            chart = (payload.get("chart", {}).get("result") or [{}])[0]
            meta = chart.get("meta", {})
            quote = (chart.get("indicators", {}).get("quote") or [{}])[0]
            timestamps = chart.get("timestamp") or []
            regular_time = meta.get("regularMarketTime") or (timestamps[-1] if timestamps else time.time())

            result = {
                "symbol": symbol,
                "price": meta.get("regularMarketPrice") or _last_value(quote.get("close")),
                "open": meta.get("regularMarketOpen") or _first_value(quote.get("open")),
                "high": meta.get("regularMarketDayHigh") or _max_value(quote.get("high")),
                "low": meta.get("regularMarketDayLow") or _min_value(quote.get("low")),
                "volume": _last_value(quote.get("volume")),
                "change_pct": round(meta.get("regularMarketChangePercent", 0), 2),
                "timestamp": datetime.fromtimestamp(regular_time, tz=timezone.utc).isoformat().replace("+00:00", "Z"),
            }
        _cache_set(cache_key, result)
        return result
    except Exception as exc:
        logger.error("getStockPrice failed for %s: %s", symbol, exc)
        return _empty_stock_price(symbol)


def _clean_series(values: Optional[List[Any]]) -> List[Any]:
    return [value for value in values or [] if value is not None]


def _first_value(values: Optional[List[Any]]) -> Any:
    cleaned = _clean_series(values)
    return cleaned[0] if cleaned else None


def _last_value(values: Optional[List[Any]]) -> Any:
    cleaned = _clean_series(values)
    return cleaned[-1] if cleaned else None


def _max_value(values: Optional[List[Any]]) -> Any:
    cleaned = _clean_series(values)
    return max(cleaned) if cleaned else None


def _min_value(values: Optional[List[Any]]) -> Any:
    cleaned = _clean_series(values)
    return min(cleaned) if cleaned else None


def getMarketNews() -> List[Dict[str, Any]]:
    cache_key = "market_news"
    cached = _cache_get(cache_key)
    if cached:
        return cached

    feeds = [
        "https://news.google.com/rss/search?q=NIFTY&hl=en-IN&gl=IN&ceid=IN:en",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=NSEI&region=IN&lang=en-IN",
        "https://news.google.com/rss/search?q=INDIAN+STOCK+MARKET&hl=en-IN&gl=IN&ceid=IN:en",
    ]

    items: List[Dict[str, Any]] = []
    for feed in feeds:
        try:
            response = _retry_request(feed, headers={"Accept": "application/rss+xml, application/xml, text/xml"})
            root = ElementTree.fromstring(response.content)
            for item in root.findall(".//item")[:15]:
                title = (item.findtext("title") or "").strip()
                url = (item.findtext("link") or "").strip()
                published = (item.findtext("pubDate") or "").strip()
                source = (item.findtext("source") or _parse_source(url)).strip()
                if not title or not url:
                    continue
                items.append({
                    "title": title,
                    "source": source,
                    "url": url,
                    "publishedAt": _parse_date(published) if published else _now_iso(),
                })
            if items:
                break
        except Exception as exc:
            logger.warning("Market news feed failed: %s", exc)
            continue

    result = items[:12]
    _cache_set(cache_key, result)
    return result


def _prepare_nse_headers() -> Dict[str, str]:
    return {
        "User-Agent": _session.headers["User-Agent"],
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.nseindia.com/",
        "Origin": "https://www.nseindia.com",
        "Connection": "keep-alive",
    }


def _ensure_nse_cookie() -> None:
    try:
        _session.get("https://www.nseindia.com", headers=_prepare_nse_headers(), timeout=DEFAULT_TIMEOUT)
    except Exception:
        pass


def getFIIDII() -> Dict[str, Any]:
    cache_key = "fiidii"
    cached = _cache_get(cache_key)
    if cached:
        return cached

    endpoint = "https://www.nseindia.com/api/fiidiiTradeReact"
    try:
        _ensure_nse_cookie()
        response = _retry_request(endpoint, headers=_prepare_nse_headers())
        payload = response.json()
        records = payload if isinstance(payload, list) else payload.get("data") or payload.get("fiiDiiTrade") or []
        if isinstance(records, list) and records:
            fii_record = next((item for item in records if "FII" in str(item.get("category", "")).upper()), {})
            dii_record = next((item for item in records if "DII" in str(item.get("category", "")).upper()), {})
            record = {
                "date": fii_record.get("date") or dii_record.get("date"),
                "fiiBuy": fii_record.get("buyValue"),
                "fiiSell": fii_record.get("sellValue"),
                "diiBuy": dii_record.get("buyValue"),
                "diiSell": dii_record.get("sellValue"),
            }
        elif isinstance(records, dict):
            record = records
        else:
            record = {}

        result = {
            "date": record.get("tradeDate") or record.get("date") or _today(),
            "fii_buy": _number(record.get("fiiBuy") or record.get("fiiBuyQty") or record.get("fii_buy")),
            "fii_sell": _number(record.get("fiiSell") or record.get("fiiSellQty") or record.get("fii_sell")),
            "dii_buy": _number(record.get("diiBuy") or record.get("diiBuyQty") or record.get("dii_buy")),
            "dii_sell": _number(record.get("diiSell") or record.get("diiSellQty") or record.get("dii_sell")),
        }
        _cache_set(cache_key, result)
        return result
    except Exception as exc:
        logger.error("getFIIDII failed: %s", exc)
        return {
            "date": _today(),
            "fii_buy": 0,
            "fii_sell": 0,
            "dii_buy": 0,
            "dii_sell": 0,
        }


def getOptionChain(index: str) -> List[Dict[str, Any]]:
    index = index.strip().upper()
    if index not in {"NIFTY", "BANKNIFTY"}:
        index = "NIFTY"

    cache_key = f"option_chain:{index}"
    cached = _cache_get(cache_key)
    if cached:
        return cached

    endpoint = f"https://www.nseindia.com/api/option-chain-indices?symbol={index}"
    try:
        _ensure_nse_cookie()
        response = _retry_request(endpoint, headers=_prepare_nse_headers())
        payload = response.json()
        rows = payload.get("records", {}).get("data", []) or []
        simplified: List[Dict[str, Any]] = []

        for row in rows:
            strike = row.get("strikePrice")
            ce = row.get("CE") or {}
            pe = row.get("PE") or {}
            simplified.append({
                "strikePrice": strike,
                "CE_OI": _number(ce.get("openInterest")),
                "PE_OI": _number(pe.get("openInterest")),
                "CE_LTP": _number(ce.get("lastPrice")),
                "PE_LTP": _number(pe.get("lastPrice")),
            })

        simplified.sort(key=lambda item: (item.get("strikePrice") or 0))
        _cache_set(cache_key, simplified)
        return simplified
    except Exception as exc:
        logger.error("getOptionChain failed for %s: %s", index, exc)
        return []
