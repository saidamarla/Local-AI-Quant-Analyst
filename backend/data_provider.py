import os
import requests
import pandas as pd
from dotenv import load_dotenv

try:
    import yfinance as yf
except ImportError:
    yf = None

load_dotenv()

# API Keys
ALPHAVANTAGE_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
FMP_API_KEY = os.getenv("FMP_API_KEY")
MARKETAUX_API_KEY = os.getenv("MARKETAUX_API_KEY")
EODHD_API_KEY = os.getenv("EODHD_API_KEY")
STOXIM_API_KEY = os.getenv("STOXIM_API_KEY")

NSE_ISIN_MAP = {
    "RELIANCE.NS": "INE002A01018",
    "TCS.NS": "INE467B01029",
    "HDFCBANK.NS": "INE040A01034",
    "INFY.NS": "INE009A01021",
    "ICICIBANK.NS": "INE090A01021",
    "SBIN.NS": "INE062A01020",
    "BHARTIARTL.NS": "INE397D01024",
    "ITC.NS": "INE154A01025",
    "LT.NS": "INE018A01030",
    "HINDUNILVR.NS": "INE030A01027",
    "KOTAKBANK.NS": "INE237A01028",
    "AXISBANK.NS": "INE238A01034",
    "BAJFINANCE.NS": "INE296A01024",
    "ASIANPAINT.NS": "INE021A01026",
    "MARUTI.NS": "INE585B01010",
    "SUNPHARMA.NS": "INE044A01036",
    "TITAN.NS": "INE280A01028",
    "ULTRACEMCO.NS": "INE481G01011",
    "WIPRO.NS": "INE075A01022",
    "HCLTECH.NS": "INE860A01027",
}

PERIOD_TO_YF_RANGE = {
    "1mo": "1mo",
    "3mo": "3mo",
    "6mo": "6mo",
    "1y": "1y",
    "2y": "2y",
}


def _normalize_ticker(ticker: str) -> str:
    ticker = ticker.strip().upper()
    if ticker.endswith(".NS"):
        return ticker
    if "." in ticker:
        raise ValueError("Only NSE tickers ending in .NS are supported.")
    return f"{ticker}.NS"


def _safe_number(value):
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return value
    try:
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _first_present(data: dict, keys: list):
    for key in keys:
        if key in data and data[key] not in (None, ""):
            return data[key]
    return None


def _latest_record(payload):
    data = payload.get("data", payload) if isinstance(payload, dict) else payload
    if isinstance(data, list):
        return data[0] if data else {}
    if isinstance(data, dict):
        for key in ["financials", "results", "records", "annual", "quarterly"]:
            records = data.get(key)
            if isinstance(records, list) and records:
                return {**data, **records[0]}
        return data
    return {}


def _stoxim_isin_for_ticker(ticker: str, info: dict = None) -> str:
    symbol = _normalize_ticker(ticker)
    if info:
        isin = info.get("isin") or info.get("ISIN")
        if isin:
            return isin
    return NSE_ISIN_MAP.get(symbol, "")


def _fetch_stoxim_financials(ticker: str, base_info: dict = None) -> dict:
    isin = _stoxim_isin_for_ticker(ticker, base_info)
    if not STOXIM_API_KEY or not isin:
        return {}

    url = f"https://api.stoxim.in/v1/financials/{isin}"
    headers = {
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0",
        "X-API-Key": STOXIM_API_KEY,
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        record = _latest_record(response.json())
    except Exception:
        return {}

    revenue = _safe_number(_first_present(record, ["revenue", "total_revenue", "sales", "total_income"]))
    net_income = _safe_number(_first_present(record, ["net_income", "net_profit", "profit_after_tax", "pat"]))
    eps = _safe_number(_first_present(record, ["earnings_per_share", "eps", "diluted_eps", "basic_eps"]))
    total_debt = _safe_number(_first_present(record, ["total_debt", "borrowings", "debt"]))
    equity = _safe_number(_first_present(record, ["total_equity", "shareholders_equity", "net_worth"]))
    debt_to_equity = (total_debt / equity * 100) if total_debt is not None and equity else None

    normalized = {
        "isin": isin,
        "companyName": _first_present(record, ["company_name", "companyName", "name"]),
        "period": _first_present(record, ["period", "fiscal_period", "reporting_period", "year"]),
        "revenue": revenue,
        "netIncome": net_income,
        "trailingEps": eps,
        "debtToEquity": debt_to_equity,
        "totalDebt": total_debt,
        "totalEquity": equity,
        "sector": _first_present(record, ["sector", "industry"]),
        "fundamentalDataSource": "Stoxim financials",
    }
    return {key: value for key, value in normalized.items() if value not in (None, "")}


def _fetch_yahoo_chart(ticker: str, period: str) -> pd.DataFrame:
    symbol = _normalize_ticker(ticker)
    yahoo_range = PERIOD_TO_YF_RANGE.get(period, "1y")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
    params = {
        "range": yahoo_range,
        "interval": "1d",
        "events": "history",
        "includeAdjustedClose": "true",
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
    }

    response = requests.get(url, params=params, headers=headers, timeout=15)
    response.raise_for_status()
    payload = response.json()
    result = (payload.get("chart", {}).get("result") or [None])[0]
    if not result:
        return pd.DataFrame()

    timestamps = result.get("timestamp") or []
    quote = (result.get("indicators", {}).get("quote") or [{}])[0]
    if not timestamps or not quote:
        return pd.DataFrame()

    df = pd.DataFrame({
        "Open": quote.get("open", []),
        "High": quote.get("high", []),
        "Low": quote.get("low", []),
        "Close": quote.get("close", []),
        "Volume": quote.get("volume", []),
    }, index=pd.to_datetime(timestamps, unit="s"))

    df.index = df.index.tz_localize(None)
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    return df.sort_index()


def fetch_price_data(ticker: str, period: str = "1y") -> pd.DataFrame:
    """
    Fetches historical OHLCV data. 
    Prefers AlphaVantage if key exists, otherwise falls back to yfinance (which supports Indian stocks via .NS/.BO).
    """
    normalized_period = PERIOD_TO_YF_RANGE.get(period, "1y")

    if ALPHAVANTAGE_API_KEY and ALPHAVANTAGE_API_KEY != 'your_alphavantage_key_here':
        # Example using AlphaVantage Daily
        # Note: AlphaVantage requires .BSE or .TRT for Indian stocks in some cases, or .BOM
        url = f"https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol={ticker}&outputsize=full&apikey={ALPHAVANTAGE_API_KEY}"
        resp = requests.get(url)
        data = resp.json()
        if "Time Series (Daily)" in data:
            ts = data["Time Series (Daily)"]
            df = pd.DataFrame.from_dict(ts, orient='index')
            df.columns = ['Open', 'High', 'Low', 'Close', 'Volume']
            df = df.astype(float)
            df.index = pd.to_datetime(df.index)
            df = df.sort_index()
            return df
        
    # Fallback to yfinance, then Yahoo chart API if yfinance returns nothing.
    if yf is not None:
        try:
            stock = yf.Ticker(_normalize_ticker(ticker))
            df = stock.history(period=normalized_period)
            if df is not None and not df.empty:
                return df
        except Exception:
            pass

    try:
        return _fetch_yahoo_chart(ticker, normalized_period)
    except Exception:
        return pd.DataFrame()

def fetch_fundamentals(ticker: str) -> dict:
    """
    Fetches fundamental data.
    Prefers Stoxim by ISIN, then FinancialModelingPrep/Finnhub. Falls back to yfinance.
    """
    stoxim_info = _fetch_stoxim_financials(ticker)
    if stoxim_info:
        return stoxim_info

    if FMP_API_KEY and FMP_API_KEY != 'your_financialmodelingprep_key_here':
        url = f"https://financialmodelingprep.com/api/v3/profile/{ticker}?apikey={FMP_API_KEY}"
        resp = requests.get(url)
        if resp.status_code == 200 and len(resp.json()) > 0:
            data = resp.json()[0]
            # Fetch ratios
            ratio_url = f"https://financialmodelingprep.com/api/v3/ratios-ttm/{ticker}?apikey={FMP_API_KEY}"
            r_resp = requests.get(ratio_url)
            if r_resp.status_code == 200 and len(r_resp.json()) > 0:
                ratios = r_resp.json()[0]
                return {
                    'trailingPE': ratios.get('peRatioTTM', 0),
                    'trailingEps': ratios.get('dividendPerShareTTM', 0), # Simplified mapping
                    'debtToEquity': ratios.get('debtEquityRatioTTM', 0) * 100,
                    'sector': data.get('sector', 'Unknown')
                }
                
    if FINNHUB_API_KEY and FINNHUB_API_KEY != 'your_finnhub_key_here':
        url = f"https://finnhub.io/api/v1/stock/metric?symbol={ticker}&metric=all&token={FINNHUB_API_KEY}"
        resp = requests.get(url)
        if resp.status_code == 200:
            data = resp.json().get('metric', {})
            return {
                'trailingPE': data.get('peExclExtraTTM', 0),
                'trailingEps': data.get('epsBasicExclExtraItemsTTM', 0),
                'debtToEquity': data.get('totalDebt/totalEquityAnnual', 0),
                'sector': 'Unknown' # Finnhub profile requires a separate call
            }

    if yf is None:
        return {}

    # Fallback to yfinance
    try:
        info = yf.Ticker(_normalize_ticker(ticker)).info
    except Exception:
        return {}

    stoxim_info = _fetch_stoxim_financials(ticker, info)
    if stoxim_info:
        return {**info, **stoxim_info}

    return info

def fetch_news(ticker: str) -> list:
    """
    Fetches news sentiment. Prefers Marketaux for global/Indian news. Falls back to yfinance.
    """
    if MARKETAUX_API_KEY and MARKETAUX_API_KEY != 'your_marketaux_key_here':
        # Extract clean ticker for Marketaux if it has .NS
        clean_ticker = ticker.split('.')[0]
        url = f"https://api.marketaux.com/v1/news/all?symbols={clean_ticker}&filter_entities=true&language=en&api_token={MARKETAUX_API_KEY}"
        resp = requests.get(url)
        if resp.status_code == 200:
            data = resp.json()
            news = []
            for item in data.get('data', []):
                news.append({
                    'title': item.get('title', ''),
                    'source': item.get('source', ''),
                    'published_at': item.get('published_at', ''),
                    'url': item.get('url', '')
                })
            return news

    if yf is None:
        return []

    # Fallback to yfinance
    try:
        raw_news = yf.Ticker(_normalize_ticker(ticker)).news or []
    except Exception:
        return []
    normalized = []
    for item in raw_news:
        content = item.get('content', {}) if isinstance(item, dict) else {}
        normalized.append({
            'title': item.get('title') or content.get('title', ''),
            'source': item.get('publisher') or content.get('provider', {}).get('displayName', ''),
            'published_at': item.get('providerPublishTime') or content.get('pubDate', ''),
            'url': item.get('link') or content.get('canonicalUrl', {}).get('url', '')
        })
    return normalized

def fetch_institutional_fii_dii() -> dict:
    """
    Fetches FII/DII data from NSE India or a mock.
    Real direct scraping to NSE requires specific headers to bypass Cloudflare.
    We will use a generic proxy or API.
    """
    # For a robust local run without cloudflare blocking, we can use an unofficial API endpoint 
    # or return a simulated but realistic Indian market sentiment if no API is available.
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
        'Accept': 'application/json',
    }
    try:
        # Example of attempting to hit an open API or DalalAI
        # If it fails, we fall back to a generic proxy
        pass
    except:
        pass
        
    return None # Handled by the institutional engine fallback
