def analyze_institutional(info: dict) -> dict:
    """
    Analyzes Institutional flow. For Indian markets, FII/DII daily net flows are critical.
    Since real-time FII/DII requires either NSE direct scraping or an API (DalalAI/EODHD),
    this engine checks if we have fundamental proxy data or simulated FII/DII flow.
    """
    # In a fully integrated system with NSE API:
    # fii_net_flow = get_fii_net() 
    # dii_net_flow = get_dii_net()
    
    # As a fallback proxy for Indian stocks, if we don't have direct FII data,
    # we simulate the analysis based on standard ownership metrics or return a neutral 
    # placeholder waiting for API keys.
    
    signal = "Neutral"
    explanation = "Institutional (FII/DII) activity data requires an active NSE/DalalAI API key. Assuming standard participation without extreme inflows or outflows."
    
    if info and 'institutionsPercentHeld' in info:
        inst_own = info.get('institutionsPercentHeld', 0)
        if inst_own:
            inst_own_pct = inst_own * 100
            if inst_own_pct > 40:
                signal = "Bullish"
                explanation = f"Foreign and Domestic institutions hold roughly {inst_own_pct:.1f}% of shares, indicating strong 'smart money' conviction."
            elif inst_own_pct < 15:
                signal = "Bearish"
                explanation = f"Low institutional holding ({inst_own_pct:.1f}%) suggests FIIs/DIIs are avoiding the stock."

    return {
        "overall_signal": signal,
        "explanation": explanation
    }
