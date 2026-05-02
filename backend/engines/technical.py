import pandas as pd
from ta.momentum import RSIIndicator, StochasticOscillator, WilliamsRIndicator
from ta.trend import ADXIndicator, EMAIndicator, MACD, SMAIndicator
from ta.volatility import AverageTrueRange, BollingerBands
from ta.volume import OnBalanceVolumeIndicator


def _signal_score(signal: str) -> int:
    if "Bullish" in signal:
        return 1
    if "Bearish" in signal:
        return -1
    return 0


def _safe_float(value, fallback=0):
    try:
        if pd.isna(value):
            return fallback
        return float(value)
    except (TypeError, ValueError):
        return fallback


INDICATOR_SYMBOLS = {
    "SMA": "MA",
    "EMA": "EMA",
    "RSI": "RSI",
    "MACD": "MACD",
    "Bollinger Bands": "BB",
    "Stochastic": "STO",
    "Williams %R": "W%R",
    "ADX": "ADX",
    "ATR": "ATR",
    "OBV": "OBV",
    "Volume": "VOL",
}


def _indicator(symbol_key: str, value: str, signal: str, explanation: str, group: str) -> dict:
    return {
        "symbol": INDICATOR_SYMBOLS[symbol_key],
        "group": group,
        "value": value,
        "signal": signal,
        "explanation": explanation,
    }


def analyze_technical(df: pd.DataFrame) -> dict:
    if df is None or df.empty or len(df) < 20:
        return {
            "overall_signal": "Neutral",
            "indicators": {},
            "summary": "Insufficient data for technical analysis (need at least 20 trading sessions)."
        }
    
    close = df['Close']
    high = df['High']
    low = df['Low']
    volume = df['Volume']
    
    short_window = 20 if len(df) < 50 else 50
    long_window = 60 if len(df) < 200 else 200

    sma_short = SMAIndicator(close=close, window=short_window).sma_indicator()
    sma_long = SMAIndicator(close=close, window=long_window).sma_indicator()
    ema_20 = EMAIndicator(close=close, window=20).ema_indicator()
    ema_50 = EMAIndicator(close=close, window=50 if len(df) >= 50 else 20).ema_indicator()
    rsi = RSIIndicator(close=close, window=14).rsi()
    macd = MACD(close=close)
    macd_line = macd.macd()
    macd_signal = macd.macd_signal()
    macd_hist = macd.macd_diff()
    bb = BollingerBands(close=close, window=20, window_dev=2)
    bb_high = bb.bollinger_hband()
    bb_low = bb.bollinger_lband()
    bb_mid = bb.bollinger_mavg()
    stoch = StochasticOscillator(high=high, low=low, close=close, window=14, smooth_window=3).stoch()
    williams = WilliamsRIndicator(high=high, low=low, close=close, lbp=14).williams_r()
    adx = ADXIndicator(high=high, low=low, close=close, window=14).adx()
    atr = AverageTrueRange(high=high, low=low, close=close, window=14).average_true_range()
    obv = OnBalanceVolumeIndicator(close=close, volume=volume).on_balance_volume()
    
    # Current values
    current_close = close.iloc[-1]
    current_sma_short = sma_short.iloc[-1]
    current_sma_long = sma_long.iloc[-1]
    current_ema_20 = ema_20.iloc[-1]
    current_ema_50 = ema_50.iloc[-1]
    current_rsi = rsi.iloc[-1]
    current_macd = macd_line.iloc[-1]
    current_macd_signal = macd_signal.iloc[-1]
    current_macd_hist = macd_hist.iloc[-1]
    current_bb_high = bb_high.iloc[-1]
    current_bb_low = bb_low.iloc[-1]
    current_bb_mid = bb_mid.iloc[-1]
    current_stoch = stoch.iloc[-1]
    current_williams = williams.iloc[-1]
    current_adx = adx.iloc[-1]
    current_atr = atr.iloc[-1]
    obv_10d_change = obv.iloc[-1] - obv.iloc[-10] if len(obv) >= 10 else 0
    
    # Volume trend (last 5 days vs 20 days)
    vol_5d = volume.tail(5).mean()
    vol_20d = volume.tail(20).mean()
    
    # Signals
    trend_signal = "Neutral"
    if current_close > current_sma_short and current_sma_short > current_sma_long:
        trend_signal = "Bullish"
    elif current_close < current_sma_short and current_sma_short < current_sma_long:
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

    ema_signal = "Neutral"
    if current_close > current_ema_20 > current_ema_50:
        ema_signal = "Bullish"
    elif current_close < current_ema_20 < current_ema_50:
        ema_signal = "Bearish"

    bb_signal = "Neutral"
    if current_close <= current_bb_low:
        bb_signal = "Bullish (Near Lower Band)"
    elif current_close >= current_bb_high:
        bb_signal = "Bearish (Near Upper Band)"
    elif current_close > current_bb_mid:
        bb_signal = "Bullish"
    elif current_close < current_bb_mid:
        bb_signal = "Bearish"

    stoch_signal = "Neutral"
    if current_stoch < 20:
        stoch_signal = "Bullish (Oversold)"
    elif current_stoch > 80:
        stoch_signal = "Bearish (Overbought)"

    williams_signal = "Neutral"
    if current_williams < -80:
        williams_signal = "Bullish (Oversold)"
    elif current_williams > -20:
        williams_signal = "Bearish (Overbought)"

    adx_signal = "Neutral"
    if current_adx >= 25 and trend_signal == "Bullish":
        adx_signal = "Bullish (Strong Trend)"
    elif current_adx >= 25 and trend_signal == "Bearish":
        adx_signal = "Bearish (Strong Trend)"

    atr_signal = "Neutral"
    atr_pct = (current_atr / current_close * 100) if current_close else 0
    if atr_pct >= 4:
        atr_signal = "Bearish (High Volatility)"
    elif atr_pct <= 2:
        atr_signal = "Bullish (Controlled Volatility)"

    obv_signal = "Bullish" if obv_10d_change > 0 else "Bearish" if obv_10d_change < 0 else "Neutral"

    signals = [
        trend_signal,
        ema_signal,
        rsi_signal,
        macd_signal_str,
        bb_signal,
        stoch_signal,
        williams_signal,
        adx_signal,
        atr_signal,
        obv_signal,
        vol_signal,
    ]
    score = sum(_signal_score(signal) for signal in signals)
    
    overall = "Neutral"
    if score >= 3:
        overall = "Bullish"
    elif score <= -3:
        overall = "Bearish"

    return {
        "overall_signal": overall,
        "indicator_score": score,
        "indicators": {
            "SMA": _indicator("SMA", f"{short_window}D: {current_sma_short:.2f}, {long_window}D: {current_sma_long:.2f}", trend_signal, f"Price is {'above' if current_close > current_sma_short else 'below'} the {short_window}-day moving average.", "Trend"),
            "EMA": _indicator("EMA", f"20D: {_safe_float(current_ema_20):.2f}, 50D: {_safe_float(current_ema_50):.2f}", ema_signal, "EMA alignment captures the short-term trend and trend acceleration.", "Trend"),
            "RSI": _indicator("RSI", f"{current_rsi:.2f}", rsi_signal, f"RSI is at {current_rsi:.2f}, indicating {'oversold' if current_rsi < 30 else 'overbought' if current_rsi > 70 else 'neutral'} momentum.", "Momentum"),
            "MACD": _indicator("MACD", f"MACD: {current_macd:.2f}, Signal: {current_macd_signal:.2f}, Hist: {_safe_float(current_macd_hist):.2f}", macd_signal_str, f"MACD is {'bullish' if macd_signal_str == 'Bullish' else 'bearish' if macd_signal_str == 'Bearish' else 'neutral'} as line is {'above' if current_macd > current_macd_signal else 'below'} signal.", "Momentum"),
            "Bollinger Bands": _indicator("Bollinger Bands", f"Low: {_safe_float(current_bb_low):.2f}, Mid: {_safe_float(current_bb_mid):.2f}, High: {_safe_float(current_bb_high):.2f}", bb_signal, "Bollinger Bands compare price against recent volatility envelopes.", "Volatility"),
            "Stochastic": _indicator("Stochastic", f"{_safe_float(current_stoch):.2f}", stoch_signal, "Stochastic oscillator highlights short-term overbought or oversold pressure.", "Momentum"),
            "Williams %R": _indicator("Williams %R", f"{_safe_float(current_williams):.2f}", williams_signal, "Williams %R confirms whether price is stretched near its recent range.", "Momentum"),
            "ADX": _indicator("ADX", f"{_safe_float(current_adx):.2f}", adx_signal, "ADX measures trend strength; readings above 25 imply a stronger trend.", "Trend"),
            "ATR": _indicator("ATR", f"{_safe_float(current_atr):.2f} ({atr_pct:.2f}%)", atr_signal, "ATR estimates daily trading risk and stop-loss distance.", "Volatility"),
            "OBV": _indicator("OBV", f"10D Change: {_safe_float(obv_10d_change):.0f}", obv_signal, "On-balance volume tracks whether volume is confirming the price direction.", "Volume"),
            "Volume": _indicator("Volume", f"5D Avg: {vol_5d:.0f}, 20D Avg: {vol_20d:.0f}", vol_signal, f"Recent volume is {'higher' if vol_5d > vol_20d else 'lower'} than the monthly average.", "Volume"),
        },
        "summary": f"Technical view is {overall.lower()} with an indicator score of {score} across trend, momentum, volatility, and volume signals."
    }
