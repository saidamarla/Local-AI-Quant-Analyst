import pandas as pd
from ta.trend import SMAIndicator, MACD
from ta.momentum import RSIIndicator

def analyze_technical(df: pd.DataFrame) -> dict:
    if df is None or df.empty or len(df) < 200:
        return {"error": "Insufficient data for technical analysis (need 200 days)"}
    
    # Calculate Indicators
    close = df['Close']
    volume = df['Volume']
    
    # 50 & 200 SMA
    sma50 = SMAIndicator(close=close, window=50).sma_indicator()
    sma200 = SMAIndicator(close=close, window=200).sma_indicator()
    
    # RSI
    rsi = RSIIndicator(close=close, window=14).rsi()
    
    # MACD
    macd = MACD(close=close)
    macd_line = macd.macd()
    macd_signal = macd.macd_signal()
    
    # Current values
    current_close = close.iloc[-1]
    current_sma50 = sma50.iloc[-1]
    current_sma200 = sma200.iloc[-1]
    current_rsi = rsi.iloc[-1]
    current_macd = macd_line.iloc[-1]
    current_macd_signal = macd_signal.iloc[-1]
    
    # Volume trend (last 5 days vs 20 days)
    vol_5d = volume.tail(5).mean()
    vol_20d = volume.tail(20).mean()
    
    # Signals
    trend_signal = "Neutral"
    if current_close > current_sma50 and current_sma50 > current_sma200:
        trend_signal = "Bullish"
    elif current_close < current_sma50 and current_sma50 < current_sma200:
        trend_signal = "Bearish"
        
    rsi_signal = "Neutral"
    if current_rsi < 30:
        rsi_signal = "Bullish (Oversold)"
    elif current_rsi > 70:
        rsi_signal = "Bearish (Overbought)"
        
    macd_signal_str = "Neutral"
    if current_macd > current_macd_signal and current_macd > 0:
        macd_signal_str = "Bullish"
    elif current_macd < current_macd_signal and current_macd < 0:
        macd_signal_str = "Bearish"
        
    vol_signal = "Neutral"
    if vol_5d > vol_20d * 1.2 and current_close > df['Close'].iloc[-5]:
        vol_signal = "Bullish (Accumulation)"
    elif vol_5d > vol_20d * 1.2 and current_close < df['Close'].iloc[-5]:
        vol_signal = "Bearish (Distribution)"

    # Resolve overall signal
    bull_count = [trend_signal, rsi_signal, macd_signal_str, vol_signal].count("Bullish") + \
                 [trend_signal, rsi_signal, macd_signal_str, vol_signal].count("Bullish (Oversold)") + \
                 [trend_signal, rsi_signal, macd_signal_str, vol_signal].count("Bullish (Accumulation)")
    
    bear_count = [trend_signal, rsi_signal, macd_signal_str, vol_signal].count("Bearish") + \
                 [trend_signal, rsi_signal, macd_signal_str, vol_signal].count("Bearish (Overbought)") + \
                 [trend_signal, rsi_signal, macd_signal_str, vol_signal].count("Bearish (Distribution)")
    
    overall = "Neutral"
    if bull_count > bear_count and bull_count >= 2:
        overall = "Bullish"
    elif bear_count > bull_count and bear_count >= 2:
        overall = "Bearish"

    return {
        "overall_signal": overall,
        "indicators": {
            "SMA": {
                "value": f"50D: {current_sma50:.2f}, 200D: {current_sma200:.2f}",
                "signal": trend_signal,
                "explanation": f"Price is {'above' if current_close > current_sma50 else 'below'} the 50-day moving average."
            },
            "RSI": {
                "value": f"{current_rsi:.2f}",
                "signal": rsi_signal,
                "explanation": f"RSI is at {current_rsi:.2f}, indicating {'oversold' if current_rsi < 30 else 'overbought' if current_rsi > 70 else 'neutral'} momentum."
            },
            "MACD": {
                "value": f"MACD: {current_macd:.2f}, Signal: {current_macd_signal:.2f}",
                "signal": macd_signal_str,
                "explanation": f"MACD is {'bullish' if macd_signal_str == 'Bullish' else 'bearish' if macd_signal_str == 'Bearish' else 'neutral'} as line is {'above' if current_macd > current_macd_signal else 'below'} signal."
            },
            "Volume": {
                "value": f"5D Avg: {vol_5d:.0f}, 20D Avg: {vol_20d:.0f}",
                "signal": vol_signal,
                "explanation": f"Recent volume is {'higher' if vol_5d > vol_20d else 'lower'} than the monthly average."
            }
        }
    }
