#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
道氏理论分析引擎
识别趋势方向、支撑阻力、均线排列、趋势阶段
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from common.kline_loader import load_kline


def calc_ma(klines: list[dict], period: int, field: str = "close") -> list[float]:
    """计算移动平均"""
    values = [k[field] for k in klines]
    result = []
    for i in range(len(values)):
        if i < period - 1:
            result.append(None)
        else:
            result.append(sum(values[i - period + 1:i + 1]) / period)
    return result


def find_swing_points(klines: list[dict], window: int = 5) -> tuple[list[dict], list[dict]]:
    """找波段高低点（局部极值）"""
    highs = []
    lows = []

    for i in range(window, len(klines) - window):
        is_high = all(klines[i]["high"] >= klines[j]["high"]
                      for j in range(i - window, i + window + 1) if j != i)
        is_low = all(klines[i]["low"] <= klines[j]["low"]
                     for j in range(i - window, i + window + 1) if j != i)

        if is_high:
            highs.append({
                "index": i,
                "date": klines[i].get("date", ""),
                "price": klines[i]["high"],
            })
        if is_low:
            lows.append({
                "index": i,
                "date": klines[i].get("date", ""),
                "price": klines[i]["low"],
            })

    return highs, lows


def determine_primary_trend(highs: list[dict], lows: list[dict]) -> dict:
    """判断主要趋势方向"""
    if len(highs) < 2 or len(lows) < 2:
        return {"direction": "unknown", "strength": 0, "description": "数据不足"}

    # 检查高点序列
    higher_highs = sum(1 for i in range(1, len(highs)) if highs[i]["price"] > highs[i - 1]["price"])
    lower_highs = sum(1 for i in range(1, len(highs)) if highs[i]["price"] < highs[i - 1]["price"])

    # 检查低点序列
    higher_lows = sum(1 for i in range(1, len(lows)) if lows[i]["price"] > lows[i - 1]["price"])
    lower_lows = sum(1 for i in range(1, len(lows)) if lows[i]["price"] < lows[i - 1]["price"])

    total_h = max(higher_highs + lower_highs, 1)
    total_l = max(higher_lows + lower_lows, 1)

    up_score = (higher_highs / total_h + higher_lows / total_l) / 2
    down_score = (lower_highs / total_h + lower_lows / total_l) / 2

    if up_score > 0.6:
        direction = "uptrend"
        strength = up_score
        desc = f"上升趋势(高点更高{higher_highs}次, 低点更高{higher_lows}次)"
    elif down_score > 0.6:
        direction = "downtrend"
        strength = down_score
        desc = f"下降趋势(高点更低{lower_highs}次, 低点更低{lower_lows}次)"
    else:
        direction = "sideways"
        strength = 0.5
        desc = "横盘震荡(高低点无明确规律)"

    return {"direction": direction, "strength": round(strength, 2), "description": desc}


def determine_secondary_trend(klines: list[dict], primary: dict) -> dict:
    """判断次要趋势（最近的回调/反弹）"""
    if len(klines) < 10:
        return {"direction": "unknown", "description": "数据不足"}

    recent = klines[-10:]
    start_price = recent[0]["close"]
    end_price = recent[-1]["close"]
    change_pct = (end_price - start_price) / start_price * 100

    if primary["direction"] == "uptrend":
        if change_pct < -3:
            return {"direction": "pullback", "change_pct": round(change_pct, 2),
                    "description": f"主升趋势中回调{abs(change_pct):.1f}%(次要趋势)"}
        else:
            return {"direction": "continuation", "change_pct": round(change_pct, 2),
                    "description": "主升趋势延续中"}
    elif primary["direction"] == "downtrend":
        if change_pct > 3:
            return {"direction": "bounce", "change_pct": round(change_pct, 2),
                    "description": f"主跌趋势中反弹{change_pct:.1f}%(次要趋势)"}
        else:
            return {"direction": "continuation", "change_pct": round(change_pct, 2),
                    "description": "主跌趋势延续中"}
    else:
        return {"direction": "ranging", "change_pct": round(change_pct, 2),
                "description": f"震荡区间内波动{change_pct:.1f}%"}


def find_support_resistance(highs: list[dict], lows: list[dict], current_price: float) -> dict:
    """识别关键支撑阻力位"""
    resistance_levels = sorted(
        [h["price"] for h in highs if h["price"] > current_price],
    )[:3]

    support_levels = sorted(
        [l["price"] for l in lows if l["price"] < current_price],
        reverse=True,
    )[:3]

    return {
        "nearest_resistance": resistance_levels[0] if resistance_levels else None,
        "resistance_levels": resistance_levels,
        "nearest_support": support_levels[0] if support_levels else None,
        "support_levels": support_levels,
    }


def analyze_ma_alignment(klines: list[dict]) -> dict:
    """分析均线排列状态"""
    ma5 = calc_ma(klines, 5)
    ma10 = calc_ma(klines, 10)
    ma20 = calc_ma(klines, 20)
    ma60 = calc_ma(klines, 60)

    last_idx = len(klines) - 1
    mas = {}
    if ma5[last_idx] is not None:
        mas["MA5"] = round(ma5[last_idx], 2)
    if ma10[last_idx] is not None:
        mas["MA10"] = round(ma10[last_idx], 2)
    if ma20[last_idx] is not None:
        mas["MA20"] = round(ma20[last_idx], 2)
    if ma60[last_idx] is not None:
        mas["MA60"] = round(ma60[last_idx], 2)

    current_price = klines[last_idx]["close"]
    above_count = sum(1 for v in mas.values() if current_price > v)
    total = len(mas)

    if total == 0:
        alignment = "数据不足"
    elif above_count == total:
        alignment = "多头排列(价格在所有均线上方)"
    elif above_count == 0:
        alignment = "空头排列(价格在所有均线下方)"
    elif above_count >= total * 0.7:
        alignment = "偏多排列"
    elif above_count <= total * 0.3:
        alignment = "偏空排列"
    else:
        alignment = "均线交织(方向不明)"

    # 检查金叉/死叉
    cross = ""
    if ma5[last_idx] and ma10[last_idx] and last_idx > 0:
        if ma5[last_idx - 1] and ma10[last_idx - 1]:
            if ma5[last_idx] > ma10[last_idx] and ma5[last_idx - 1] <= ma10[last_idx - 1]:
                cross = "MA5上穿MA10(金叉)"
            elif ma5[last_idx] < ma10[last_idx] and ma5[last_idx - 1] >= ma10[last_idx - 1]:
                cross = "MA5下穿MA10(死叉)"

    return {"values": mas, "alignment": alignment, "cross": cross}


def determine_trend_phase(primary: dict, klines: list[dict], highs: list[dict], lows: list[dict]) -> str:
    """判断趋势阶段"""
    if primary["direction"] == "uptrend":
        if len(klines) < 30:
            return "数据不足"
        vol_early = sum(k["volume"] for k in klines[:len(klines) // 3])
        vol_late = sum(k["volume"] for k in klines[-len(klines) // 3:])

        price_change = (klines[-1]["close"] - klines[0]["close"]) / klines[0]["close"]

        if vol_late < vol_early * 0.7 and price_change > 0.1:
            return "分配期(上涨末段，量能萎缩，注意风险)"
        elif vol_late > vol_early * 1.3:
            return "参与期(主升浪，量价齐升)"
        else:
            return "积累期(底部吸筹，量能温和)"

    elif primary["direction"] == "downtrend":
        vol_late = sum(k["volume"] for k in klines[-len(klines) // 3:])
        vol_mid = sum(k["volume"] for k in klines[len(klines) // 3:2 * len(klines) // 3])

        if vol_late < vol_mid * 0.6:
            return "恐慌期末段(抛压衰竭，可能接近底部)"
        else:
            return "下跌中段(趋势延续)"

    return "震荡阶段(无明确趋势)"


def generate_signals(primary: dict, secondary: dict, sr: dict,
                     ma_info: dict, phase: str, klines: list[dict]) -> dict:
    """生成交易信号"""
    signals = {"buy": [], "sell": [], "hold": [], "summary": ""}
    current_price = klines[-1]["close"]

    # 趋势方向信号
    if primary["direction"] == "uptrend":
        signals["hold"].append(f"主趋势向上(强度{primary['strength']})")
        if secondary["direction"] == "pullback":
            signals["buy"].append(f"上升趋势中回调，关注支撑位买入机会")
    elif primary["direction"] == "downtrend":
        signals["hold"].append(f"主趋势向下(强度{primary['strength']})")
        if secondary["direction"] == "bounce":
            signals["sell"].append("下降趋势中反弹，反弹可能是减仓机会")

    # 支撑阻力
    if sr["nearest_support"]:
        dist = (current_price - sr["nearest_support"]) / current_price * 100
        if dist < 2:
            signals["buy"].append(f"接近支撑位{sr['nearest_support']:.2f}(距离{dist:.1f}%)")
    if sr["nearest_resistance"]:
        dist = (sr["nearest_resistance"] - current_price) / current_price * 100
        if dist < 2:
            signals["sell"].append(f"接近阻力位{sr['nearest_resistance']:.2f}(距离{dist:.1f}%)")

    # 均线
    if "多头" in ma_info["alignment"]:
        signals["buy"].append(ma_info["alignment"])
    elif "空头" in ma_info["alignment"]:
        signals["sell"].append(ma_info["alignment"])
    if ma_info["cross"]:
        if "金叉" in ma_info["cross"]:
            signals["buy"].append(ma_info["cross"])
        elif "死叉" in ma_info["cross"]:
            signals["sell"].append(ma_info["cross"])

    # 阶段
    if "分配期" in phase:
        signals["sell"].append(phase)
    elif "积累期" in phase or "恐慌期末段" in phase:
        signals["buy"].append(phase)

    # 综合
    buy_count = len(signals["buy"])
    sell_count = len(signals["sell"])
    if buy_count > sell_count:
        signals["summary"] = f"道氏理论偏多: 趋势{primary['direction']}, {buy_count}个看多信号"
    elif sell_count > buy_count:
        signals["summary"] = f"道氏理论偏空: 趋势{primary['direction']}, {sell_count}个看空信号"
    else:
        signals["summary"] = f"道氏理论中性: 趋势{primary['direction']}, 多空平衡"

    return signals


def analyze(code: str, period: str = "day", count: int = 120) -> dict:
    klines = load_kline(code, period, count)
    if not klines or len(klines) < 20:
        return {"code": code, "error": "K线数据不足(需要至少20根)"}

    highs, lows = find_swing_points(klines, window=3)
    primary = determine_primary_trend(highs, lows)
    secondary = determine_secondary_trend(klines, primary)
    current_price = klines[-1]["close"]
    sr = find_support_resistance(highs, lows, current_price)
    ma_info = analyze_ma_alignment(klines)
    phase = determine_trend_phase(primary, klines, highs, lows)
    signals = generate_signals(primary, secondary, sr, ma_info, phase, klines)

    return {
        "code": code,
        "period": period,
        "kline_count": len(klines),
        "current_price": current_price,
        "primary_trend": primary,
        "secondary_trend": secondary,
        "trend_phase": phase,
        "support_resistance": sr,
        "ma_alignment": ma_info,
        "swing_highs": highs[-5:],
        "swing_lows": lows[-5:],
        "signals": signals,
    }


def main():
    import io
    if os.name == "nt":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="道氏理论分析")
    parser.add_argument("--code", required=True, help="股票代码")
    parser.add_argument("--period", default="day", help="K线周期")
    parser.add_argument("--count", type=int, default=120, help="K线数量")
    args = parser.parse_args()

    result = analyze(args.code, args.period, args.count)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
