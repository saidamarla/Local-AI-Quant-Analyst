from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import math
import pandas as pd
import json
import os
from datetime import datetime
from typing import List, Optional

from engines.technical import analyze_technical
from engines.fundamental import analyze_fundamental
from engines.sentiment import analyze_sentiment
from engines.institutional import analyze_institutional
from engines.decision import generate_decision
from engines.forecast import generate_forecast
from config import DATA_DIR, WATCHLIST_FILE, PORTFOLIO_FILE, HISTORY_FILE, HOST, PORT

app = FastAPI(title="Local Stock Market Analysis API")

# Get allowed origins from environment variable
# Format: comma-separated list of origins (e.g., "http://localhost:3000,https://myapp.vercel.app")
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS", 
    "http://localhost:3000,http://localhost:5173"  # Default for local development
).split(",")

# Clean up origins (strip whitespace)
ALLOWED_ORIGINS = [origin.strip() for origin in ALLOWED_ORIGINS if origin.strip()]

# Ensure data directory exists
os.makedirs(DATA_DIR, exist_ok=True)

# Helper functions for file storage
def load_json_file(filepath: str, default=None):
    if default is None:
        default = {}
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r') as f:
                return json.load(f)
        except:
            return default
    return default

def save_json_file(filepath: str, data):
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)

# Pydantic models
class WatchlistItem(BaseModel):
    ticker: str
    added_at: Optional[str] = None

class PortfolioItem(BaseModel):
    ticker: str
    quantity: float
    avg_cost: float
    added_at: Optional[str] = None

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AnalysisResponse(BaseModel):
    ticker: str
    recommendation: str
    reasoning: str
    graphical_description: str
    confidence: int
    risk_level: str
    score: float
    technical: dict
    fundamental: dict
    sentiment: dict
    institutional: dict
    price_data: list
    snapshot: dict
    selected_period: str
    headlines: list
    forecast: dict
    suggestion_tile: dict


PERIOD_WINDOWS = {
    "1mo": 30,
    "3mo": 90,
    "6mo": 180,
    "1y": 365,
    "2y": 730,
}

NSE_FALLBACK_STOCKS = [
    {"symbol": "RELIANCE.NS", "name": "Reliance Industries Ltd", "exchange": "NSE"},
    {"symbol": "TCS.NS", "name": "Tata Consultancy Services Ltd", "exchange": "NSE"},
    {"symbol": "HDFCBANK.NS", "name": "HDFC Bank Ltd", "exchange": "NSE"},
    {"symbol": "INFY.NS", "name": "Infosys Ltd", "exchange": "NSE"},
    {"symbol": "ICICIBANK.NS", "name": "ICICI Bank Ltd", "exchange": "NSE"},
    {"symbol": "SBIN.NS", "name": "State Bank of India", "exchange": "NSE"},
    {"symbol": "BHARTIARTL.NS", "name": "Bharti Airtel Ltd", "exchange": "NSE"},
    {"symbol": "ITC.NS", "name": "ITC Ltd", "exchange": "NSE"},
    {"symbol": "LT.NS", "name": "Larsen and Toubro Ltd", "exchange": "NSE"},
    {"symbol": "HINDUNILVR.NS", "name": "Hindustan Unilever Ltd", "exchange": "NSE"},
    {"symbol": "KOTAKBANK.NS", "name": "Kotak Mahindra Bank Ltd", "exchange": "NSE"},
    {"symbol": "AXISBANK.NS", "name": "Axis Bank Ltd", "exchange": "NSE"},
    {"symbol": "BAJFINANCE.NS", "name": "Bajaj Finance Ltd", "exchange": "NSE"},
    {"symbol": "ASIANPAINT.NS", "name": "Asian Paints Ltd", "exchange": "NSE"},
    {"symbol": "MARUTI.NS", "name": "Maruti Suzuki India Ltd", "exchange": "NSE"},
    {"symbol": "SUNPHARMA.NS", "name": "Sun Pharmaceutical Industries Ltd", "exchange": "NSE"},
    {"symbol": "TITAN.NS", "name": "Titan Company Ltd", "exchange": "NSE"},
    {"symbol": "ULTRACEMCO.NS", "name": "UltraTech Cement Ltd", "exchange": "NSE"},
    {"symbol": "WIPRO.NS", "name": "Wipro Ltd", "exchange": "NSE"},
    {"symbol": "HCLTECH.NS", "name": "HCL Technologies Ltd", "exchange": "NSE"},
]

NSE_SECTORS = {
    "RELIANCE.NS": "Energy",
    "TCS.NS": "Information Technology",
    "HDFCBANK.NS": "Financial Services",
    "INFY.NS": "Information Technology",
    "ICICIBANK.NS": "Financial Services",
    "SBIN.NS": "Financial Services",
    "BHARTIARTL.NS": "Telecommunication",
    "ITC.NS": "FMCG",
    "LT.NS": "Construction",
    "HINDUNILVR.NS": "FMCG",
    "KOTAKBANK.NS": "Financial Services",
    "AXISBANK.NS": "Financial Services",
    "BAJFINANCE.NS": "Financial Services",
    "ASIANPAINT.NS": "Consumer Durables",
    "MARUTI.NS": "Automobile",
    "SUNPHARMA.NS": "Healthcare",
    "TITAN.NS": "Consumer Durables",
    "ULTRACEMCO.NS": "Construction Materials",
    "WIPRO.NS": "Information Technology",
    "HCLTECH.NS": "Information Technology",
}


def normalize_nse_ticker(ticker: str) -> str:
    symbol = ticker.strip().upper()
    if not symbol:
        raise HTTPException(status_code=400, detail="Enter an NSE stock symbol.")
    if symbol.endswith(".NS"):
        return symbol
    if "." in symbol:
        raise HTTPException(status_code=400, detail="Only NSE stocks are supported. Use symbols like RELIANCE or RELIANCE.NS.")
    return f"{symbol}.NS"


def sector_for_ticker(ticker: str, info: dict) -> str:
    sector = info.get("sector") or info.get("industry")
    if sector and sector != "Unknown":
        return sector
    return NSE_SECTORS.get(ticker.upper(), "Unknown")


def build_snapshot(df, info: dict, ticker: str) -> dict:
    if df is None or df.empty:
        return {}

    latest = df.iloc[-1]
    previous_close = df["Close"].iloc[-2] if len(df) > 1 else latest["Close"]
    change = latest["Close"] - previous_close
    change_pct = (change / previous_close * 100) if previous_close else 0
    period_high = info.get("fiftyTwoWeekHigh") or df["High"].max()
    period_low = info.get("fiftyTwoWeekLow") or df["Low"].min()
    annualized_volatility = (
        df["Close"].pct_change().dropna().std() * math.sqrt(252) * 100
        if len(df) > 2
        else 0
    )

    if annualized_volatility >= 35:
        risk_level = "High"
    elif annualized_volatility >= 20:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    distance_to_high = ((period_high - latest["Close"]) / period_high * 100) if period_high else 0
    bounce_from_low = ((latest["Close"] - period_low) / period_low * 100) if period_low else 0

    return {
        "last_close": round(float(latest["Close"]), 2),
        "day_change": round(float(change), 2),
        "day_change_pct": round(float(change_pct), 2),
        "period_high": round(float(period_high), 2) if period_high else None,
        "period_low": round(float(period_low), 2) if period_low else None,
        "distance_to_high_pct": round(float(distance_to_high), 2),
        "bounce_from_low_pct": round(float(bounce_from_low), 2),
        "avg_volume_20d": round(float(df["Volume"].tail(20).mean()), 0) if "Volume" in df else 0,
        "annualized_volatility_pct": round(float(annualized_volatility), 2),
        "risk_level": risk_level,
        "sector": sector_for_ticker(ticker, info),
    }


def enrich_fundamental_fallback(info: dict, df: pd.DataFrame, ticker: str) -> dict:
    enriched = dict(info or {})
    if df is not None and not df.empty:
        enriched.setdefault("fiftyTwoWeekHigh", float(df["High"].tail(252).max()))
        enriched.setdefault("fiftyTwoWeekLow", float(df["Low"].tail(252).min()))
    enriched.setdefault("sector", sector_for_ticker(ticker, enriched))
    enriched.setdefault("fundamentalDataSource", "Yahoo Finance / NSE price fallback")
    return enriched


def filter_price_window(df: pd.DataFrame, period: str) -> pd.DataFrame:
    days = PERIOD_WINDOWS.get(period, 365)
    cutoff = df.index.max() - pd.Timedelta(days=days)
    filtered = df[df.index >= cutoff]
    return filtered if not filtered.empty else df


@app.get("/analyze/{ticker}")
async def analyze_stock(ticker: str, period: str = Query(default="1y")):
    try:
        from data_provider import fetch_price_data, fetch_fundamentals, fetch_news
        nse_ticker = normalize_nse_ticker(ticker)
        
        # Fetch Data via APIs
        normalized_period = period.lower()
        if normalized_period not in PERIOD_WINDOWS:
            normalized_period = "1y"

        df = fetch_price_data(nse_ticker, "2y")
        if df is None or df.empty:
            raise HTTPException(status_code=404, detail="No historical NSE data found for ticker.")
        chart_df = filter_price_window(df, normalized_period)
            
        # Format price data for frontend charting
        price_data = []
        for index, row in chart_df.iterrows():
            price_data.append({
                "time": index.strftime('%Y-%m-%d'),
                "open": row["Open"],
                "high": row["High"],
                "low": row["Low"],
                "close": row["Close"],
                "volume": row.get("Volume", 0)
            })
            
        # Get info for fundamentals and institutional
        info = fetch_fundamentals(nse_ticker)
        info = enrich_fundamental_fallback(info, df, nse_ticker)
        
        # Get news for sentiment
        news = fetch_news(nse_ticker)
        
        # Run Engines
        tech_analysis = analyze_technical(df)
        fund_analysis = analyze_fundamental(info)
        sent_analysis = analyze_sentiment(news)
        inst_analysis = analyze_institutional(info)
        
        # Generate Decision
        decision = generate_decision(tech_analysis, fund_analysis, sent_analysis, inst_analysis)
        forecast = generate_forecast(df, decision["recommendation"], decision["score"], decision["risk_level"])
        trade_plan = forecast.get("trade_plan", {})
        snapshot = build_snapshot(df, info, nse_ticker)
        suggestion_tile = {
            "ticker": nse_ticker,
            "sector": snapshot.get("sector"),
            "action": decision["recommendation"],
            "confidence": decision["confidence"],
            "risk_level": decision["risk_level"],
            "score": decision["score"],
            "last_close": snapshot.get("last_close"),
            "target_price": forecast.get("target_price"),
            "stop_loss": forecast.get("stop_loss"),
            "entry_low": trade_plan.get("entry_low"),
            "entry_high": trade_plan.get("entry_high"),
            "target_1": trade_plan.get("target_1"),
            "target_2": trade_plan.get("target_2"),
            "risk_reward": trade_plan.get("risk_reward"),
            "plan_type": trade_plan.get("plan_type"),
            "expected_return_pct": forecast.get("expected_return_pct"),
            "forecast_direction": forecast.get("direction"),
            "horizon": forecast.get("horizon"),
            "reason": decision.get("short_reason", decision["reasoning"][:160]),
        }
        headlines = [
            {
                "title": item.get("title", ""),
                "source": item.get("source", ""),
                "published_at": item.get("published_at", ""),
                "url": item.get("url", ""),
            }
            for item in news[:5]
            if item.get("title")
        ]

        return {
            "ticker": nse_ticker,
            "recommendation": decision["recommendation"],
            "reasoning": decision["reasoning"],
            "graphical_description": decision["graphical_description"],
            "confidence": decision["confidence"],
            "risk_level": decision["risk_level"],
            "score": decision["score"],
            "technical": tech_analysis,
            "fundamental": fund_analysis,
            "sentiment": sent_analysis,
            "institutional": inst_analysis,
            "price_data": price_data,
            "snapshot": snapshot,
            "selected_period": normalized_period,
            "headlines": headlines,
            "forecast": forecast,
            "suggestion_tile": suggestion_tile,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/suggest")
async def suggest_stocks():
    """
    Provide Indian stock tickers.
    """
    suggestions = [
        {
            "ticker": "RELIANCE.NS",
            "justification": "Reliance Industries is a heavyweight in the Indian market. Fundamentally robust with diverse revenue streams. Technically, it often dictates the Nifty 50 trend, showing strong support near key SMAs. FII/DII activity is usually high."
        },
        {
            "ticker": "TCS.NS",
            "justification": "Tata Consultancy Services offers massive stability. Technically, it is a defensive play during market volatility. Fundamentals highlight superb margins and low debt. Sentiment remains steady due to consistent deal wins."
        },
        {
            "ticker": "HDFCBANK.NS",
            "justification": "HDFC Bank provides a solid fundamental valuation post-merger. Technical indicators show consolidation with potential accumulation. It's a favorite among DIIs, providing strong structural support."
        }
    ]
    return {"suggestions": suggestions}

@app.get("/search")
async def search_ticker(q: str):
    import requests
    if not q:
        return {"results": []}
    normalized_query = q.strip().upper()
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={q}&quotesCount=8&newsCount=0"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    try:
        resp = requests.get(url, headers=headers, timeout=5)
        data = resp.json()
        results = []
        seen = set()
        for quote in data.get('quotes', []):
            symbol = (quote.get('symbol') or '').upper()
            exchange = (quote.get('exchange') or '').upper()
            exchange_display = quote.get('exchDisp', quote.get('exchange', ''))
            is_nse_equity = (
                quote.get('quoteType') == 'EQUITY'
                and symbol.endswith('.NS')
                and exchange in ['NSI', 'NSE']
            )
            if is_nse_equity and symbol not in seen:
                seen.add(symbol)
                results.append({
                    "symbol": symbol,
                    "name": quote.get('shortname', quote.get('longname', '')),
                    "exchange": exchange_display or "NSE"
                })
        for stock in NSE_FALLBACK_STOCKS:
            haystack = f"{stock['symbol']} {stock['name']}".upper()
            if normalized_query in haystack and stock["symbol"] not in seen:
                seen.add(stock["symbol"])
                results.append(stock)
        return {"results": results}
    except Exception as e:
        results = [
            stock for stock in NSE_FALLBACK_STOCKS
            if normalized_query in f"{stock['symbol']} {stock['name']}".upper()
        ]
        return {"results": results[:8]}

# ============== WATCHLIST ENDPOINTS ==============
@app.get("/watchlist")
async def get_watchlist():
    """Get all stocks in the watchlist"""
    data = load_json_file(WATCHLIST_FILE, {"watchlist": []})
    return data

@app.post("/watchlist/add")
async def add_to_watchlist(item: WatchlistItem):
    """Add a stock to the watchlist"""
    data = load_json_file(WATCHLIST_FILE, {"watchlist": []})
    ticker = item.ticker.upper()
    
    # Check if already exists
    for stock in data["watchlist"]:
        if stock["ticker"] == ticker:
            raise HTTPException(status_code=400, detail=f"{ticker} already in watchlist")
    
    data["watchlist"].append({
        "ticker": ticker,
        "added_at": item.added_at or datetime.now().isoformat()
    })
    save_json_file(WATCHLIST_FILE, data)
    return {"message": f"{ticker} added to watchlist", "watchlist": data["watchlist"]}

@app.delete("/watchlist/remove/{ticker}")
async def remove_from_watchlist(ticker: str):
    """Remove a stock from the watchlist"""
    data = load_json_file(WATCHLIST_FILE, {"watchlist": []})
    ticker = ticker.upper()
    
    data["watchlist"] = [s for s in data["watchlist"] if s["ticker"] != ticker]
    save_json_file(WATCHLIST_FILE, data)
    return {"message": f"{ticker} removed from watchlist", "watchlist": data["watchlist"]}

# ============== PORTFOLIO ENDPOINTS ==============
@app.get("/portfolio")
async def get_portfolio():
    """Get all stocks in the portfolio"""
    data = load_json_file(PORTFOLIO_FILE, {"portfolio": []})
    return data

@app.post("/portfolio/add")
async def add_to_portfolio(item: PortfolioItem):
    """Add a stock to the portfolio"""
    data = load_json_file(PORTFOLIO_FILE, {"portfolio": []})
    ticker = item.ticker.upper()
    
    # Check if already exists
    existing = None
    for i, stock in enumerate(data["portfolio"]):
        if stock["ticker"] == ticker:
            existing = i
            break
    
    if existing is not None:
        # Update existing position
        data["portfolio"][existing] = {
            "ticker": ticker,
            "quantity": item.quantity,
            "avg_cost": item.avg_cost,
            "added_at": data["portfolio"][existing].get("added_at", datetime.now().isoformat())
        }
    else:
        # Add new position
        data["portfolio"].append({
            "ticker": ticker,
            "quantity": item.quantity,
            "avg_cost": item.avg_cost,
            "added_at": item.added_at or datetime.now().isoformat()
        })
    
    save_json_file(PORTFOLIO_FILE, data)
    return {"message": f"{ticker} added to portfolio", "portfolio": data["portfolio"]}

@app.delete("/portfolio/remove/{ticker}")
async def remove_from_portfolio(ticker: str):
    """Remove a stock from the portfolio"""
    data = load_json_file(PORTFOLIO_FILE, {"portfolio": []})
    ticker = ticker.upper()
    
    data["portfolio"] = [s for s in data["portfolio"] if s["ticker"] != ticker]
    save_json_file(PORTFOLIO_FILE, data)
    return {"message": f"{ticker} removed from portfolio", "portfolio": data["portfolio"]}

# ============== ANALYSIS HISTORY ENDPOINTS ==============
@app.get("/history")
async def get_analysis_history(ticker: Optional[str] = None, limit: int = 50):
    """Get analysis history, optionally filtered by ticker"""
    data = load_json_file(HISTORY_FILE, {"history": []})
    
    history = data.get("history", [])
    if ticker:
        ticker = ticker.upper()
        history = [h for h in history if h["ticker"] == ticker]
    
    return {"history": sorted(history, key=lambda x: x.get("analyzed_at", ""), reverse=True)[:limit]}

@app.post("/history/save")
async def save_analysis(analysis_data: dict):
    """Save an analysis to history"""
    data = load_json_file(HISTORY_FILE, {"history": []})
    
    analysis_record = {
        "ticker": analysis_data.get("ticker", "").upper(),
        "recommendation": analysis_data.get("recommendation", ""),
        "score": analysis_data.get("score", 0),
        "analyzed_at": datetime.now().isoformat(),
        "snapshot": analysis_data.get("snapshot", {})
    }
    
    data["history"].append(analysis_record)
    save_json_file(HISTORY_FILE, data)
    return {"message": "Analysis saved to history", "record": analysis_record}

# ============== PORTFOLIO VALUATION ==============
@app.get("/portfolio/valuation")
async def get_portfolio_valuation():
    """Get current market prices and P&L for all portfolio items"""
    from market_data import getStockPrice
    data = load_json_file(PORTFOLIO_FILE, {"portfolio": []})
    portfolio = data.get("portfolio", [])
    
    valuation = []
    for item in portfolio:
        ticker = item["ticker"]
        price_info = getStockPrice(ticker)
        current_price = price_info.get("price")
        
        if current_price:
            pnl = (current_price - item["avg_cost"]) * item["quantity"]
            pnl_pct = ((current_price / item["avg_cost"]) - 1) * 100
            valuation.append({
                "ticker": ticker,
                "current_price": current_price,
                "pnl": round(pnl, 2),
                "pnl_pct": round(pnl_pct, 2)
            })
    return {"valuation": valuation}

# ============== MARKET SECTOR PERFORMANCE ==============
@app.get("/market/sectors")
async def get_sector_performance():
    """Calculate performance across major NSE sectors"""
    from market_data import getStockPrice
    # Representative stocks for major sectors
    sector_map = {
        "IT": ["TCS.NS", "INFY.NS", "WIPRO.NS", "HCLTECH.NS"],
        "Banking": ["HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "KOTAKBANK.NS"],
        "Energy": ["RELIANCE.NS", "ONGC.NS", "BPCL.NS"],
        "FMCG": ["ITC.NS", "HINDUNILVR.NS", "NESTLEIND.NS"],
        "Auto": ["MARUTI.NS", "TATAMOTORS.NS", "M&M.NS"]
    }
    
    performance = []
    for sector, tickers in sector_map.items():
        changes = []
        for t in tickers:
            price_info = getStockPrice(t)
            changes.append(price_info.get("change_pct", 0))
        avg_change = round(sum(changes)/len(changes), 2) if changes else 0
        performance.append({"sector": sector, "change": avg_change})
    return {"sectors": performance}

# ============== MARKET PULSE ENDPOINT ==============
@app.get("/market/pulse")
async def get_market_pulse():
    """Get institutional activity and global market news"""
    from market_data import getFIIDII, getMarketNews
    try:
        # Fetch sector changes using top index stocks
        sector_stocks = {
            "Nifty IT": "TCS.NS",
            "Nifty Bank": "HDFCBANK.NS",
            "Nifty FMCG": "ITC.NS",
            "Nifty Energy": "RELIANCE.NS",
            "Nifty Auto": "MARUTI.NS"
        }
        sectors = []
        for name, ticker in sector_stocks.items():
            p = getStockPrice(ticker)
            sectors.append({"name": name, "change": p.get("change_pct", 0)})

        return {
            "fii_dii": getFIIDII(),
            "news": getMarketNews(),
            "sectors": sectors
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)
