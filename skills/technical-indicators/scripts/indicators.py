#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
经典技术指标计算引擎
支持: MACD, KDJ, BOLL, RSI, MA, ATR, CCI, WR
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from common.kline_loader import load_kline


# ==================== 基础计算函数 ====================

def ema(values: list[float], period: int) -> list[float]:
    """指数移动平均"""
    result = [values[0]]
    k = 2 / (period + 1)
    for i in range(1, len(values)):
        result.append(values[i] * k + result[-1] * (1 - k))
    return result


def sma(values: list[float], period: int) -> list[float]:
    """简单移动平均"""
    result = []
    for i in range(len(values)):
        if i < period - 1:
            result.append(sum(values[:i + 1]) / (i + 1))
        else:
            result.append(sum(values[i - period + 1:i + 1]) / period)
    return result


def sma_cn(values: list[float], n: int, m: int) -> list[float]:
    """中国式SMA: SMA(X, N, M) = (M*X + (N-M)*PREV) / N"""
    result = [values[0]]
    for i in range(1, len(values)):
        result.append((m * values[i] + (n - m) * result[-1]) / n)
    return result


# ==================== MACD ====================

def calc_macd(klines: list[dict], fast: int = 12, slow: int = 26, signal: int = 9) -> dict:
    """计算MACD: DIF, DEA, MACD柱"""
    closes = [k["close"] for k in klines]
    ema_fast = ema(closes, fast)
    ema_slow = ema(closes, slow)

    dif = [ema_fast[i] - ema_slow[i] for i in range(len(closes))]
    dea = ema(dif, signal)
    macd_bar = [(dif[i] - dea[i]) * 2 for i in range(len(closes))]

    # 信号判断
    last_dif, last_dea, last_bar = dif[-1], dea[-1], macd_bar[-1]
    prev_dif, prev_dea = dif[-2], dea[-2]

    sig = "neutral"
    desc = ""

    # 金叉/死叉
    if prev_dif <= prev_dea and last_dif > last_dea:
        sig = "bullish"
        desc = "MACD金叉(DIF上穿DEA)"
    elif prev_dif >= prev_dea and last_dif < last_dea:
        sig = "bearish"
        desc = "MACD死叉(DIF下穿DEA)"
    elif last_dif > last_dea and last_dif > 0:
        sig = "bullish"
        desc = "MACD零轴上方多头运行"
    elif last_dif < last_dea and last_dif < 0:
        sig = "bearish"
        desc = "MACD零轴下方空头运行"
    elif last_bar > 0 and last_bar < macd_bar[-2]:
        desc = "MACD红柱缩短，上涨动能减弱"
    elif last_bar < 0 and last_bar > macd_bar[-2]:
        desc = "MACD绿柱缩短，下跌动能减弱"
    else:
        desc = f"DIF={last_dif:.3f}, DEA={last_dea:.3f}"

    return {
        "name": "MACD",
        "params": f"({fast},{slow},{signal})",
        "values": {
            "DIF": round(last_dif, 3),
            "DEA": round(last_dea, 3),
            "MACD": round(last_bar, 3),
        },
        "history": [{"DIF": round(dif[i], 3), "DEA": round(dea[i], 3), "MACD": round(macd_bar[i], 3)}
                    for i in range(-5, 0)],
        "signal": sig,
        "description": desc,
    }


# ==================== KDJ ====================

def calc_kdj(klines: list[dict], n: int = 9, m1: int = 3, m2: int = 3) -> dict:
    """计算KDJ指标"""
    highs = [k["high"] for k in klines]
    lows = [k["low"] for k in klines]
    closes = [k["close"] for k in klines]

    rsv_list = []
    for i in range(len(klines)):
        start = max(0, i - n + 1)
        hn = max(highs[start:i + 1])
        ln = min(lows[start:i + 1])
        if hn == ln:
            rsv_list.append(50.0)
        else:
            rsv_list.append((closes[i] - ln) / (hn - ln) * 100)

    k_values = sma_cn(rsv_list, m1, 1)
    d_values = sma_cn(k_values, m2, 1)
    j_values = [3 * k_values[i] - 2 * d_values[i] for i in range(len(k_values))]

    last_k, last_d, last_j = k_values[-1], d_values[-1], j_values[-1]
    prev_k, prev_d = k_values[-2], d_values[-2]

    sig = "neutral"
    desc = ""

    # 金叉/死叉
    if prev_k <= prev_d and last_k > last_d:
        sig = "bullish"
        desc = "KDJ金叉(K上穿D)"
        if last_k < 20:
            desc += "，低位金叉信号较强"
    elif prev_k >= prev_d and last_k < last_d:
        sig = "bearish"
        desc = "KDJ死叉(K下穿D)"
        if last_k > 80:
            desc += "，高位死叉信号较强"
    elif last_k > 80 and last_d > 80:
        sig = "bearish"
        desc = f"KDJ超买区(K={last_k:.1f}, D={last_d:.1f})"
    elif last_k < 20 and last_d < 20:
        sig = "bullish"
        desc = f"KDJ超卖区(K={last_k:.1f}, D={last_d:.1f})"
    elif last_j > 100:
        sig = "bearish"
        desc = f"J值超高({last_j:.1f}>100)，短期见顶风险"
    elif last_j < 0:
        sig = "bullish"
        desc = f"J值极低({last_j:.1f}<0)，短期见底可能"
    else:
        desc = f"K={last_k:.1f}, D={last_d:.1f}, J={last_j:.1f}"

    return {
        "name": "KDJ",
        "params": f"({n},{m1},{m2})",
        "values": {"K": round(last_k, 2), "D": round(last_d, 2), "J": round(last_j, 2)},
        "history": [{"K": round(k_values[i], 2), "D": round(d_values[i], 2), "J": round(j_values[i], 2)}
                    for i in range(-5, 0)],
        "signal": sig,
        "description": desc,
    }


# ==================== 布林带 ====================

def calc_boll(klines: list[dict], period: int = 20, std_mult: float = 2.0) -> dict:
    """计算布林带"""
    closes = [k["close"] for k in klines]
    mid = sma(closes, period)

    upper = []
    lower = []
    bandwidth = []
    for i in range(len(closes)):
        if i < period - 1:
            upper.append(None)
            lower.append(None)
            bandwidth.append(None)
        else:
            window = closes[i - period + 1:i + 1]
            std = (sum((x - mid[i]) ** 2 for x in window) / period) ** 0.5
            upper.append(mid[i] + std_mult * std)
            lower.append(mid[i] - std_mult * std)
            bw = (upper[-1] - lower[-1]) / mid[i] * 100 if mid[i] else 0
            bandwidth.append(bw)

    last_price = closes[-1]
    last_upper = upper[-1]
    last_mid = mid[-1]
    last_lower = lower[-1]
    last_bw = bandwidth[-1]
    prev_bw = bandwidth[-2] if bandwidth[-2] else last_bw

    sig = "neutral"
    desc = ""

    if last_price > last_upper:
        sig = "bearish"
        desc = f"价格突破布林上轨({last_upper:.2f})，短期超买"
    elif last_price < last_lower:
        sig = "bullish"
        desc = f"价格跌破布林下轨({last_lower:.2f})，短期超卖"
    elif last_bw < prev_bw * 0.8 and last_bw < 5:
        desc = f"布林带收口(带宽{last_bw:.1f}%)，即将变盘"
    elif last_bw > prev_bw * 1.3:
        desc = f"布林带开口扩张(带宽{last_bw:.1f}%)，波动加大"
    elif last_price > last_mid:
        sig = "bullish"
        desc = f"价格在中轨上方运行(中轨{last_mid:.2f})"
    else:
        sig = "bearish"
        desc = f"价格在中轨下方运行(中轨{last_mid:.2f})"

    return {
        "name": "BOLL",
        "params": f"({period},{std_mult})",
        "values": {
            "upper": round(last_upper, 2),
            "mid": round(last_mid, 2),
            "lower": round(last_lower, 2),
            "bandwidth": round(last_bw, 2),
            "price_position": round((last_price - last_lower) / (last_upper - last_lower) * 100, 1) if last_upper != last_lower else 50,
        },
        "signal": sig,
        "description": desc,
    }


# ==================== RSI ====================

def calc_rsi(klines: list[dict], period: int = 14) -> dict:
    """计算RSI"""
    closes = [k["close"] for k in klines]
    gains = []
    losses = []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))

    if len(gains) < period:
        return {"name": "RSI", "values": {}, "signal": "neutral", "description": "数据不足"}

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    rsi_values = []
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        if avg_loss == 0:
            rsi_values.append(100.0)
        else:
            rs = avg_gain / avg_loss
            rsi_values.append(100 - 100 / (1 + rs))

    if not rsi_values:
        return {"name": "RSI", "values": {}, "signal": "neutral", "description": "数据不足"}

    last_rsi = rsi_values[-1]
    sig = "neutral"
    desc = ""

    if last_rsi > 80:
        sig = "bearish"
        desc = f"RSI严重超买({last_rsi:.1f}>80)"
    elif last_rsi > 70:
        sig = "bearish"
        desc = f"RSI超买区({last_rsi:.1f}>70)"
    elif last_rsi < 20:
        sig = "bullish"
        desc = f"RSI严重超卖({last_rsi:.1f}<20)"
    elif last_rsi < 30:
        sig = "bullish"
        desc = f"RSI超卖区({last_rsi:.1f}<30)"
    elif 40 <= last_rsi <= 60:
        desc = f"RSI中性区({last_rsi:.1f})"
    else:
        desc = f"RSI={last_rsi:.1f}"

    return {
        "name": "RSI",
        "params": f"({period})",
        "values": {"RSI": round(last_rsi, 2)},
        "history": [round(v, 2) for v in rsi_values[-5:]],
        "signal": sig,
        "description": desc,
    }


# ==================== MA 均线系统 ====================

def calc_ma_system(klines: list[dict]) -> dict:
    """计算均线系统"""
    closes = [k["close"] for k in klines]
    periods = [5, 10, 20, 60, 120]
    ma_values = {}

    for p in periods:
        if len(closes) >= p:
            ma_values[f"MA{p}"] = round(sma(closes, p)[-1], 2)

    current = closes[-1]
    above_count = sum(1 for v in ma_values.values() if current > v)
    total = len(ma_values)

    sig = "neutral"
    desc = ""

    if total > 0:
        if above_count == total:
            sig = "bullish"
            desc = "多头排列(价格在所有均线上方)"
        elif above_count == 0:
            sig = "bearish"
            desc = "空头排列(价格在所有均线下方)"
        elif above_count >= total * 0.7:
            sig = "bullish"
            desc = f"偏多(价格在{above_count}/{total}条均线上方)"
        elif above_count <= total * 0.3:
            sig = "bearish"
            desc = f"偏空(价格在{above_count}/{total}条均线上方)"
        else:
            desc = f"均线交织(价格在{above_count}/{total}条均线上方)"

    # 检查短期金叉死叉
    if "MA5" in ma_values and "MA10" in ma_values and len(closes) > 10:
        ma5_prev = sma(closes[:-1], 5)[-1]
        ma10_prev = sma(closes[:-1], 10)[-1]
        ma5_now = ma_values["MA5"]
        ma10_now = ma_values["MA10"]
        if ma5_prev <= ma10_prev and ma5_now > ma10_now:
            desc += " | MA5金叉MA10"
        elif ma5_prev >= ma10_prev and ma5_now < ma10_now:
            desc += " | MA5死叉MA10"

    return {
        "name": "MA",
        "params": str(periods),
        "values": ma_values,
        "price": current,
        "signal": sig,
        "description": desc,
    }


# ==================== ATR ====================

def calc_atr(klines: list[dict], period: int = 14) -> dict:
    """计算ATR(真实波动幅度)"""
    tr_list = []
    for i in range(1, len(klines)):
        high = klines[i]["high"]
        low = klines[i]["low"]
        prev_close = klines[i - 1]["close"]
        tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
        tr_list.append(tr)

    if len(tr_list) < period:
        return {"name": "ATR", "values": {}, "signal": "neutral", "description": "数据不足"}

    atr_values = sma(tr_list, period)
    last_atr = atr_values[-1]
    current_price = klines[-1]["close"]
    atr_pct = last_atr / current_price * 100

    # 比较近期ATR变化
    prev_atr = atr_values[-period] if len(atr_values) > period else atr_values[0]

    desc = f"ATR={last_atr:.2f}(占价格{atr_pct:.2f}%)"
    if last_atr > prev_atr * 1.5:
        desc += "，波动率显著放大"
    elif last_atr < prev_atr * 0.6:
        desc += "，波动率明显缩小"

    return {
        "name": "ATR",
        "params": f"({period})",
        "values": {"ATR": round(last_atr, 2), "ATR_pct": round(atr_pct, 2)},
        "signal": "neutral",
        "description": desc,
        "stop_loss_ref": round(current_price - 2 * last_atr, 2),
    }


# ==================== CCI ====================

def calc_cci(klines: list[dict], period: int = 14) -> dict:
    """计算CCI(商品通道指数)"""
    tp_list = [(k["high"] + k["low"] + k["close"]) / 3 for k in klines]
    tp_ma = sma(tp_list, period)

    cci_values = []
    for i in range(period - 1, len(tp_list)):
        window = tp_list[i - period + 1:i + 1]
        md = sum(abs(x - tp_ma[i]) for x in window) / period
        if md == 0:
            cci_values.append(0)
        else:
            cci_values.append((tp_list[i] - tp_ma[i]) / (0.015 * md))

    if not cci_values:
        return {"name": "CCI", "values": {}, "signal": "neutral", "description": "数据不足"}

    last_cci = cci_values[-1]
    sig = "neutral"
    if last_cci > 200:
        sig = "bearish"
        desc = f"CCI极度超买({last_cci:.1f}>200)"
    elif last_cci > 100:
        sig = "bullish"
        desc = f"CCI强势区({last_cci:.1f}>100)"
    elif last_cci < -200:
        sig = "bullish"
        desc = f"CCI极度超卖({last_cci:.1f}<-200)"
    elif last_cci < -100:
        sig = "bearish"
        desc = f"CCI弱势区({last_cci:.1f}<-100)"
    else:
        desc = f"CCI中性({last_cci:.1f})"

    return {
        "name": "CCI",
        "params": f"({period})",
        "values": {"CCI": round(last_cci, 2)},
        "history": [round(v, 2) for v in cci_values[-5:]],
        "signal": sig,
        "description": desc,
    }


# ==================== WR(威廉指标) ====================

def calc_wr(klines: list[dict], period: int = 14) -> dict:
    """计算WR(威廉指标)"""
    wr_values = []
    for i in range(period - 1, len(klines)):
        window = klines[i - period + 1:i + 1]
        hn = max(k["high"] for k in window)
        ln = min(k["low"] for k in window)
        if hn == ln:
            wr_values.append(-50)
        else:
            wr_values.append(-(hn - klines[i]["close"]) / (hn - ln) * 100)

    if not wr_values:
        return {"name": "WR", "values": {}, "signal": "neutral", "description": "数据不足"}

    last_wr = wr_values[-1]
    sig = "neutral"
    if last_wr > -20:
        sig = "bearish"
        desc = f"WR超买({last_wr:.1f}>-20)"
    elif last_wr < -80:
        sig = "bullish"
        desc = f"WR超卖({last_wr:.1f}<-80)"
    else:
        desc = f"WR={last_wr:.1f}"

    return {
        "name": "WR",
        "params": f"({period})",
        "values": {"WR": round(last_wr, 2)},
        "history": [round(v, 2) for v in wr_values[-5:]],
        "signal": sig,
        "description": desc,
    }


# ==================== 综合分析 ====================

INDICATOR_MAP = {
    "macd": calc_macd,
    "kdj": calc_kdj,
    "boll": calc_boll,
    "rsi": calc_rsi,
    "ma": calc_ma_system,
    "atr": calc_atr,
    "cci": calc_cci,
    "wr": calc_wr,
}


def analyze(code: str, period: str = "day", count: int = 120, indicators: str = "all") -> dict:
    klines = load_kline(code, period, count)
    if not klines or len(klines) < 20:
        return {"code": code, "error": "K线数据不足(需要至少20根)"}

    if indicators == "all":
        selected = list(INDICATOR_MAP.keys())
    else:
        selected = [i.strip().lower() for i in indicators.split(",")]

    results = []
    for ind_name in selected:
        if ind_name in INDICATOR_MAP:
            results.append(INDICATOR_MAP[ind_name](klines))

    # 多指标共振统计
    bullish = [r for r in results if r.get("signal") == "bullish"]
    bearish = [r for r in results if r.get("signal") == "bearish"]
    neutral = [r for r in results if r.get("signal") == "neutral"]

    if len(bullish) >= 3:
        resonance = f"强多头共振({len(bullish)}个指标看多): " + ", ".join(r["name"] for r in bullish)
    elif len(bearish) >= 3:
        resonance = f"强空头共振({len(bearish)}个指标看空): " + ", ".join(r["name"] for r in bearish)
    elif len(bullish) > len(bearish):
        resonance = f"偏多({len(bullish)}多 vs {len(bearish)}空)"
    elif len(bearish) > len(bullish):
        resonance = f"偏空({len(bearish)}空 vs {len(bullish)}多)"
    else:
        resonance = "多空平衡，方向不明"

    return {
        "code": code,
        "period": period,
        "kline_count": len(klines),
        "current_price": klines[-1]["close"],
        "indicators": results,
        "resonance": {
            "bullish_count": len(bullish),
            "bearish_count": len(bearish),
            "neutral_count": len(neutral),
            "conclusion": resonance,
        },
    }


def main():
    import io
    if os.name == "nt":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="技术指标分析")
    parser.add_argument("--code", required=True, help="股票代码")
    parser.add_argument("--period", default="day", help="K线周期")
    parser.add_argument("--count", type=int, default=120, help="K线数量")
    parser.add_argument("--indicators", default="all", help="指标列表(逗号分隔)或all")
    args = parser.parse_args()

    result = analyze(args.code, args.period, args.count, args.indicators)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
