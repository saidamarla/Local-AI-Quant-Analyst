from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import yfinance as yf

from engines.technical import analyze_technical
from engines.fundamental import analyze_fundamental
from engines.sentiment import analyze_sentiment
from engines.institutional import analyze_institutional
from engines.decision import generate_decision

app = FastAPI(title="Local Stock Market Analysis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AnalysisResponse(BaseModel):
    ticker: str
    recommendation: str
    reasoning: str
    graphical_description: str
    technical: dict
    fundamental: dict
    sentiment: dict
    institutional: dict
    price_data: list

@app.get("/analyze/{ticker}")
async def analyze_stock(ticker: str):
    try:
        from data_provider import fetch_price_data, fetch_fundamentals, fetch_news
        
        # Fetch Data via APIs
        df = fetch_price_data(ticker)
        if df is None or df.empty:
            raise HTTPException(status_code=404, detail="No historical data found for ticker.")
            
        # Format price data for frontend charting
        price_data = []
        for index, row in df.iterrows():
            price_data.append({
                "time": index.strftime('%Y-%m-%d'),
                "open": row["Open"],
                "high": row["High"],
                "low": row["Low"],
                "close": row["Close"],
                "volume": row.get("Volume", 0)
            })
            
        # Get info for fundamentals and institutional
        info = fetch_fundamentals(ticker)
        
        # Get news for sentiment
        news = fetch_news(ticker)
        
        # Run Engines
        tech_analysis = analyze_technical(df)
        fund_analysis = analyze_fundamental(info)
        sent_analysis = analyze_sentiment(news)
        inst_analysis = analyze_institutional(info)
        
        # Generate Decision
        decision = generate_decision(tech_analysis, fund_analysis, sent_analysis, inst_analysis)
        
        return {
            "ticker": ticker.upper(),
            "recommendation": decision["recommendation"],
            "reasoning": decision["reasoning"],
            "graphical_description": decision["graphical_description"],
            "technical": tech_analysis,
            "fundamental": fund_analysis,
            "sentiment": sent_analysis,
            "institutional": inst_analysis,
            "price_data": price_data
        }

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
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={q}&quotesCount=8&newsCount=0"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    try:
        resp = requests.get(url, headers=headers, timeout=5)
        data = resp.json()
        results = []
        for quote in data.get('quotes', []):
            if quote.get('quoteType') in ['EQUITY', 'ETF', 'MUTUALFUND']:
                results.append({
                    "symbol": quote.get('symbol'),
                    "name": quote.get('shortname', quote.get('longname', '')),
                    "exchange": quote.get('exchDisp', quote.get('exchange', ''))
                })
        return {"results": results}
    except Exception as e:
        return {"results": []}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
