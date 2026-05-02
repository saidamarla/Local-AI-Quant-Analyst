import math
from typing import Dict

import pandas as pd


def _round(value, digits=2):
    try:
        if pd.isna(value):
            return None
        return round(float(value), digits)
    except (TypeError, ValueError):
        return None


def _risk_reward(entry: float, target: float, stop: float, recommendation: str):
    if not entry or not target or not stop:
        return None
    if recommendation == "SELL":
        risk = stop - entry
        reward = entry - target
    else:
        risk = entry - stop
        reward = target - entry
    if risk <= 0 or reward <= 0:
        return None
    return _round(reward / risk)


def _trade_plan(latest: float, target: float, stop: float, support: float, resistance: float, recommendation: str, volatility: float) -> Dict:
    band_pct = max(0.003, min(0.015, volatility * 0.12))

    if recommendation == "BUY":
        entry_low = max(support, latest * (1 - band_pct))
        entry_high = latest * (1 + band_pct)
        target_1 = latest + (target - latest) * 0.55
        target_2 = target
        plan_type = "Long"
    elif recommendation == "SELL":
        entry_low = latest * (1 - band_pct)
        entry_high = min(resistance, latest * (1 + band_pct))
        target_1 = latest - (latest - target) * 0.55
        target_2 = target
        plan_type = "Short / Avoid Long"
    else:
        entry_low = max(support, latest * (1 - band_pct))
        entry_high = min(resistance, latest * (1 + band_pct))
        target_1 = resistance
        target_2 = target
        plan_type = "Wait / Range Trade"

    midpoint_entry = (entry_low + entry_high) / 2
    rr = _risk_reward(midpoint_entry, target_2, stop, recommendation)

    return {
        "plan_type": plan_type,
        "entry_low": _round(entry_low),
        "entry_high": _round(entry_high),
        "target_1": _round(target_1),
        "target_2": _round(target_2),
        "stop_loss": _round(stop),
        "risk_reward": rr,
        "summary": f"Entry zone {_round(entry_low)}-{_round(entry_high)}, T1 {_round(target_1)}, T2 {_round(target_2)}, SL {_round(stop)}.",
    }


def generate_forecast(df: pd.DataFrame, recommendation: str, score: float, risk_level: str) -> Dict:
    if df is None or df.empty or len(df) < 30:
        return {
            "direction": "Sideways",
            "horizon": "10-20 trading days",
            "target_price": None,
            "stop_loss": None,
            "expected_return_pct": 0,
            "support": None,
            "resistance": None,
            "confidence": "Low",
            "trade_plan": {
                "plan_type": "Wait",
                "entry_low": None,
                "entry_high": None,
                "target_1": None,
                "target_2": None,
                "stop_loss": None,
                "risk_reward": None,
                "summary": "Not enough historical data for an entry plan.",
            },
            "summary": "Not enough historical data for a reliable forecast.",
        }

    close = df["Close"].dropna()
    high = df["High"].dropna()
    low = df["Low"].dropna()
    latest = close.iloc[-1]
    returns = close.pct_change().dropna()
    momentum_20d = (latest / close.iloc[-20] - 1) if len(close) >= 20 and close.iloc[-20] else 0
    volatility = returns.tail(30).std() * math.sqrt(20) if len(returns) >= 30 else returns.std()
    volatility = float(volatility) if not pd.isna(volatility) else 0

    recent_high = high.tail(30).max()
    recent_low = low.tail(30).min()
    risk_multiplier = 1.3 if risk_level == "High" else 1.0 if risk_level == "Medium" else 0.75

    if recommendation == "BUY":
        direction = "Uptrend"
        move_pct = max(0.025, min(0.18, abs(momentum_20d) + volatility * 0.35))
        target = max(latest * (1 + move_pct), recent_high)
        stop = min(latest * (1 - (volatility * risk_multiplier + 0.025)), recent_low)
    elif recommendation == "SELL":
        direction = "Downtrend"
        move_pct = -max(0.025, min(0.18, abs(momentum_20d) + volatility * 0.35))
        target = min(latest * (1 + move_pct), recent_low)
        stop = max(latest * (1 + (volatility * risk_multiplier + 0.025)), recent_high)
    else:
        direction = "Sideways"
        move_pct = max(-0.03, min(0.03, momentum_20d * 0.25))
        target = latest * (1 + move_pct)
        stop = recent_low

    expected_return = ((target - latest) / latest * 100) if latest else 0
    confidence = "High" if abs(score) >= 3 else "Medium" if abs(score) >= 1.5 else "Low"
    trade_plan = _trade_plan(latest, target, stop, recent_low, recent_high, recommendation, volatility)

    return {
        "direction": direction,
        "horizon": "10-20 trading days",
        "target_price": _round(target),
        "stop_loss": _round(stop),
        "expected_return_pct": _round(expected_return),
        "support": _round(recent_low),
        "resistance": _round(recent_high),
        "confidence": confidence,
        "trade_plan": trade_plan,
        "summary": f"{direction} forecast with {confidence.lower()} conviction based on recent momentum, volatility, support, resistance, and risk-reward.",
    }
