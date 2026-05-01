def analyze_fundamental(info: dict) -> dict:
    if not info:
        return {"error": "No fundamental data available"}
    
    # Extract metrics safely
    pe_ratio = info.get('trailingPE') or info.get('forwardPE', 0)
    eps = info.get('trailingEps') or info.get('forwardEps', 0)
    debt_to_equity = info.get('debtToEquity', 0)
    sector = info.get('sector', 'Unknown')
    
    # Evaluate P/E
    pe_signal = "Neutral"
    if pe_ratio > 0 and pe_ratio < 15:
        pe_signal = "Bullish (Undervalued)"
    elif pe_ratio > 30:
        pe_signal = "Bearish (Overvalued)"
    elif pe_ratio <= 0:
        pe_signal = "Bearish (Negative Earnings)"
        
    # Evaluate EPS growth (proxy using absolute EPS for simplicity if growth isn't directly available)
    eps_signal = "Neutral"
    if eps > 0:
        eps_signal = "Bullish"
    elif eps < 0:
        eps_signal = "Bearish"
        
    # Evaluate Debt-to-Equity (usually presented as a percentage in YF, e.g. 150 = 1.5x)
    de_signal = "Neutral"
    if debt_to_equity > 0 and debt_to_equity < 50:
        de_signal = "Bullish (Low Debt)"
    elif debt_to_equity > 200:
        de_signal = "Bearish (High Debt)"

    # Resolve overall signal
    bull_count = [pe_signal, eps_signal, de_signal].count("Bullish") + \
                 [pe_signal, eps_signal, de_signal].count("Bullish (Undervalued)") + \
                 [pe_signal, eps_signal, de_signal].count("Bullish (Low Debt)")
                 
    bear_count = [pe_signal, eps_signal, de_signal].count("Bearish") + \
                 [pe_signal, eps_signal, de_signal].count("Bearish (Overvalued)") + \
                 [pe_signal, eps_signal, de_signal].count("Bearish (Negative Earnings)") + \
                 [pe_signal, eps_signal, de_signal].count("Bearish (High Debt)")
    
    overall = "Neutral"
    if bull_count > bear_count:
        overall = "Bullish"
    elif bear_count > bull_count:
        overall = "Bearish"

    return {
        "overall_signal": overall,
        "metrics": {
            "P/E Ratio": {
                "value": f"{pe_ratio:.2f}" if pe_ratio else "N/A",
                "signal": pe_signal,
                "explanation": f"A P/E of {pe_ratio:.2f} suggests the stock is {pe_signal.split(' ')[0].lower()}."
            },
            "EPS": {
                "value": f"{eps:.2f}" if eps else "N/A",
                "signal": eps_signal,
                "explanation": f"Earnings per share is {'positive' if eps > 0 else 'negative'}, indicating {eps_signal.lower()} profitability."
            },
            "Debt-to-Equity": {
                "value": f"{debt_to_equity:.2f}%" if debt_to_equity else "N/A",
                "signal": de_signal,
                "explanation": f"Debt-to-equity ratio implies a {de_signal.split(' ')[0].lower()} balance sheet."
            },
            "Market Cap": {
                "value": f"{(info.get('marketCap', 0) / 1e9):.2f}B" if info.get('marketCap') else "N/A",
                "signal": "Neutral",
                "explanation": "Total market value of the company's outstanding shares."
            },
            "Dividend Yield": {
                "value": f"{(info.get('dividendYield', 0) * 100):.2f}%" if info.get('dividendYield') else "N/A",
                "signal": "Neutral",
                "explanation": "Annual dividend paid relative to the stock price."
            },
            "P/B Ratio": {
                "value": f"{info.get('priceToBook', 0):.2f}" if info.get('priceToBook') else "N/A",
                "signal": "Neutral",
                "explanation": "Compares market value to book value."
            },
            "52W High": {
                "value": f"{info.get('fiftyTwoWeekHigh', 0):.2f}" if info.get('fiftyTwoWeekHigh') else "N/A",
                "signal": "Neutral",
                "explanation": "Highest price over the last year."
            },
            "52W Low": {
                "value": f"{info.get('fiftyTwoWeekLow', 0):.2f}" if info.get('fiftyTwoWeekLow') else "N/A",
                "signal": "Neutral",
                "explanation": "Lowest price over the last year."
            }
        },
        "sector": sector,
        "summary": f"Long-term quality shows {overall.lower()} potential with valuation risk considered."
    }
