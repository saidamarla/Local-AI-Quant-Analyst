def generate_decision(tech: dict, fund: dict, sent: dict, inst: dict) -> dict:
    # Extract overall signals
    tech_sig = tech.get('overall_signal', 'Neutral')
    fund_sig = fund.get('overall_signal', 'Neutral')
    sent_sig = sent.get('overall_signal', 'Neutral')
    inst_sig = inst.get('overall_signal', 'Neutral')
    
    signals = [tech_sig, fund_sig, sent_sig, inst_sig]
    
    # Weighting: Tech (1.5), Fund (1.5), Sent (1.0), Inst (1.0)
    score = 0
    weights = {'Bullish': 1, 'Bearish': -1, 'Neutral': 0}
    
    score += weights.get(tech_sig, 0) * 1.5
    score += weights.get(fund_sig, 0) * 1.5
    score += weights.get(sent_sig, 0) * 1.0
    score += weights.get(inst_sig, 0) * 1.0
    
    recommendation = "HOLD"
    if score >= 1.5:
        recommendation = "BUY"
    elif score <= -1.5:
        recommendation = "SELL"

    confidence = min(95, max(45, int((abs(score) / 5.0) * 100) if recommendation != "HOLD" else 55))
    risk_level = "Medium"
    if tech_sig == "Bearish" and fund_sig == "Bearish":
        risk_level = "High"
    elif tech_sig == "Bullish" and fund_sig == "Bullish" and sent_sig != "Bearish":
        risk_level = "Low"
        
    # Generate Reasoning (150-250 words)
    reasoning_parts = []
    
    # Intro
    reasoning_parts.append(f"The combined analysis yields a {recommendation} recommendation, driven by a synthesis of technical trends, fundamental valuation, market sentiment, and institutional activity.")
    
    # Tech
    if tech_sig == 'Bullish':
        reasoning_parts.append("Technically, the asset exhibits strong momentum and trend confirmation, trading favorably relative to key moving averages and volume-weighted accumulation patterns.")
    elif tech_sig == 'Bearish':
        reasoning_parts.append("Technical indicators reflect bearish distribution; price action has breached critical support moving averages while momentum oscillates in weakness.")
    else:
        reasoning_parts.append("Technical charts present a mixed or neutral picture, suggesting consolidation without a definitive directional breakout.")
        
    # Fund
    if fund_sig == 'Bullish':
        reasoning_parts.append("Fundamentally, the valuation metrics (P/E, EPS) indicate the company is high-quality or undervalued, offering a strong margin of safety against its debt load.")
    elif fund_sig == 'Bearish':
        reasoning_parts.append("Fundamentals raise concern, highlighting potential overvaluation, constrained earnings growth, or elevated debt-to-equity risks.")
    else:
        reasoning_parts.append("Fundamental metrics are average for its sector, balancing moderate valuation with acceptable earnings performance.")
        
    # Sent
    if sent_sig == 'Bullish':
        reasoning_parts.append("Recent news sentiment is distinctly positive, acting as a catalyst for near-term price appreciation.")
    elif sent_sig == 'Bearish':
        reasoning_parts.append("Current market sentiment is negative, heavily weighed down by pessimistic headlines which may deter buying pressure.")
    else:
        reasoning_parts.append("Overall media sentiment remains neutral, providing neither significant tailwinds nor headwinds.")
        
    # Inst
    if inst_sig == 'Bullish':
        reasoning_parts.append("Furthermore, robust institutional accumulation (DIIs/FIIs) underscores long-term 'smart money' confidence, structurally supporting the price.")
    elif inst_sig == 'Bearish':
        reasoning_parts.append("Meanwhile, lower or declining institutional participation signals caution, as professional outflows leave retail investors vulnerable.")
    else:
        reasoning_parts.append("Institutional holding is stable, indicating maintenance of current positions rather than aggressive capital inflows.")
        
    # Conclusion / Conflict Resolution
    if score > 0 and (tech_sig == 'Bearish' or fund_sig == 'Bearish'):
        reasoning_parts.append("Although there are isolated bearish concerns, the overarching positive consensus mitigates these risks.")
    elif score < 0 and (tech_sig == 'Bullish' or fund_sig == 'Bullish'):
        reasoning_parts.append("Despite some positive highlights, the systemic weakness across multiple factors demands a cautious stance.")
    else:
        reasoning_parts.append("The uniform alignment across analytical dimensions solidifies the final verdict.")

    reasoning = " ".join(reasoning_parts)
    short_reason = f"{tech_sig} technicals, {fund_sig.lower()} fundamentals, {sent_sig.lower()} sentiment, and {inst_sig.lower()} institutional signal produce a {recommendation} call."
    
    # Graphic Description
    graphic_desc = f"Visuals support this {recommendation}. The candlestick chart alongside the 50-day and 200-day Moving Averages illustrates the current trend context. RSI and MACD sub-charts confirm the {tech_sig.lower()} momentum, while volume bars validate recent accumulation or distribution phases."

    return {
        "recommendation": recommendation,
        "reasoning": reasoning,
        "short_reason": short_reason,
        "graphical_description": graphic_desc,
        "signals": {
            "technical": tech_sig,
            "fundamental": fund_sig,
            "sentiment": sent_sig,
            "institutional": inst_sig
        },
        "confidence": confidence,
        "risk_level": risk_level,
        "score": score
    }
