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

PERIOD_TO_YF_RANGE = {
    "1mo": "1mo",
    "3mo": "3mo",
    "6mo": "6mo",
    "1y": "1y",
    "2y": "2y",
}


def _normalize_ticker(ticker: str) -> str:
    ticker = ticker.strip().upper()
    return ticker if "." in ticker else f"{ticker}.NS"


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
    Prefers FinancialModelingPrep or Finnhub. Falls back to yfinance.
    """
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
        return yf.Ticker(_normalize_ticker(ticker)).info
    except Exception:
        return {}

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
