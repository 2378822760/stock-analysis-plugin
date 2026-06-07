#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
缠中说禅(缠论)分析引擎
核心流程: K线合并 → 分型识别 → 笔划分 → 线段划分 → 中枢识别 → 背驰判断 → 买卖点
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from common.kline_loader import load_kline


def merge_klines(klines: list[dict]) -> list[dict]:
    """K线包含关系处理（合并）"""
    if len(klines) < 2:
        return klines

    merged = [klines[0].copy()]
    merged[0]["_idx"] = 0
    direction = 1  # 1=up, -1=down

    for i in range(1, len(klines)):
        curr = klines[i]
        prev = merged[-1]

        if prev["high"] >= curr["high"] and prev["low"] <= curr["low"]:
            # prev 包含 curr
            if direction == 1:
                prev["low"] = max(prev["low"], curr["low"])
            else:
                prev["high"] = min(prev["high"], curr["high"])
        elif curr["high"] >= prev["high"] and curr["low"] <= prev["low"]:
            # curr 包含 prev
            if direction == 1:
                prev["high"] = max(prev["high"], curr["high"])
                prev["low"] = max(prev["low"], curr["low"])
            else:
                prev["high"] = min(prev["high"], curr["high"])
                prev["low"] = min(prev["low"], curr["low"])
        else:
            # 无包含关系
            if curr["high"] > prev["high"]:
                direction = 1
            else:
                direction = -1
            new_k = curr.copy()
            new_k["_idx"] = i
            merged.append(new_k)

    return merged


def find_fractals(merged: list[dict]) -> list[dict]:
    """识别顶分型和底分型"""
    fractals = []
    for i in range(1, len(merged) - 1):
        prev, curr, nxt = merged[i - 1], merged[i], merged[i + 1]

        if curr["high"] > prev["high"] and curr["high"] > nxt["high"]:
            fractals.append({
                "index": curr.get("_idx", i),
                "merged_index": i,
                "type": "top",
                "price": curr["high"],
                "date": curr.get("date", ""),
            })
        elif curr["low"] < prev["low"] and curr["low"] < nxt["low"]:
            fractals.append({
                "index": curr.get("_idx", i),
                "merged_index": i,
                "type": "bottom",
                "price": curr["low"],
                "date": curr.get("date", ""),
            })

    return fractals


def build_strokes(fractals: list[dict], merged: list[dict]) -> list[dict]:
    """根据分型构建笔（顶底交替，至少间隔4根合并K线）"""
    if len(fractals) < 2:
        return []

    strokes = []
    last_fractal = fractals[0]

    for i in range(1, len(fractals)):
        curr = fractals[i]
        # 顶底必须交替
        if curr["type"] == last_fractal["type"]:
            # 同类型取极值
            if curr["type"] == "top" and curr["price"] > last_fractal["price"]:
                last_fractal = curr
            elif curr["type"] == "bottom" and curr["price"] < last_fractal["price"]:
                last_fractal = curr
            continue

        # 至少间隔4根合并K线
        if curr["merged_index"] - last_fractal["merged_index"] < 4:
            continue

        direction = "up" if last_fractal["type"] == "bottom" else "down"
        strokes.append({
            "start_index": last_fractal["index"],
            "end_index": curr["index"],
            "start_date": last_fractal["date"],
            "end_date": curr["date"],
            "direction": direction,
            "high": max(last_fractal["price"], curr["price"]),
            "low": min(last_fractal["price"], curr["price"]),
        })
        last_fractal = curr

    return strokes


def find_hubs(strokes: list[dict]) -> list[dict]:
    """识别中枢（至少3笔重叠区间）"""
    if len(strokes) < 3:
        return []

    hubs = []
    i = 0
    while i < len(strokes) - 2:
        # 找3笔重叠
        s1, s2, s3 = strokes[i], strokes[i + 1], strokes[i + 2]
        zg = min(s1["high"], s2["high"], s3["high"])
        zd = max(s1["low"], s2["low"], s3["low"])

        if zg > zd:
            # 有重叠，形成中枢
            hub = {
                "zg": zg,
                "zd": zd,
                "start_index": s1["start_index"],
                "end_index": s3["end_index"],
                "start_date": s1["start_date"],
                "end_date": s3["end_date"],
                "stroke_count": 3,
            }
            # 尝试扩展中枢
            j = i + 3
            while j < len(strokes):
                sj = strokes[j]
                if sj["low"] < zg and sj["high"] > zd:
                    hub["end_index"] = sj["end_index"]
                    hub["end_date"] = sj["end_date"]
                    hub["stroke_count"] += 1
                    j += 1
                else:
                    break
            hubs.append(hub)
            i = j
        else:
            i += 1

    return hubs


def detect_divergence(strokes: list[dict], klines: list[dict]) -> list[dict]:
    """简化版背驰检测：比较连续同向笔的力度（幅度×速度）"""
    divergences = []
    if len(strokes) < 4:
        return divergences

    for i in range(2, len(strokes)):
        curr = strokes[i]
        # 找同向前笔
        prev_same = None
        for j in range(i - 2, -1, -1):
            if strokes[j]["direction"] == curr["direction"]:
                prev_same = strokes[j]
                break
        if not prev_same:
            continue

        curr_range = curr["high"] - curr["low"]
        prev_range = prev_same["high"] - prev_same["low"]
        curr_bars = max(curr["end_index"] - curr["start_index"], 1)
        prev_bars = max(prev_same["end_index"] - prev_same["start_index"], 1)

        curr_force = curr_range / curr_bars
        prev_force = prev_range / prev_bars

        if curr["direction"] == "up":
            if curr["high"] > prev_same["high"] and curr_force < prev_force * 0.7:
                divergences.append({
                    "type": "top_divergence",
                    "index": curr["end_index"],
                    "date": curr["end_date"],
                    "price": curr["high"],
                    "description": f"上涨力度衰竭({curr_force:.2f} vs {prev_force:.2f})",
                })
        else:
            if curr["low"] < prev_same["low"] and curr_force < prev_force * 0.7:
                divergences.append({
                    "type": "bottom_divergence",
                    "index": curr["end_index"],
                    "date": curr["end_date"],
                    "price": curr["low"],
                    "description": f"下跌力度衰竭({curr_force:.2f} vs {prev_force:.2f})",
                })

    return divergences


def generate_signals(strokes: list[dict], hubs: list[dict], divergences: list[dict], klines: list[dict]) -> dict:
    """生成交易信号"""
    signals = {
        "current_position": "",
        "trend": "",
        "buy_signals": [],
        "sell_signals": [],
    }

    if not strokes:
        signals["current_position"] = "数据不足，无法判断"
        return signals

    last_stroke = strokes[-1]
    current_price = klines[-1]["close"] if klines else 0

    # 趋势判断
    if last_stroke["direction"] == "up":
        signals["trend"] = "当前处于上涨笔中"
    else:
        signals["trend"] = "当前处于下跌笔中"

    # 与中枢的关系
    if hubs:
        last_hub = hubs[-1]
        if current_price > last_hub["zg"]:
            signals["current_position"] = f"价格在中枢上方(中枢区间{last_hub['zd']:.2f}-{last_hub['zg']:.2f})"
        elif current_price < last_hub["zd"]:
            signals["current_position"] = f"价格在中枢下方(中枢区间{last_hub['zd']:.2f}-{last_hub['zg']:.2f})"
        else:
            signals["current_position"] = f"价格在中枢内震荡(中枢区间{last_hub['zd']:.2f}-{last_hub['zg']:.2f})"

    # 买卖点信号
    for div in divergences[-3:]:
        if div["type"] == "bottom_divergence":
            signals["buy_signals"].append(f"底背驰信号 @ {div['date']} 价格{div['price']:.2f} - {div['description']}")
        elif div["type"] == "top_divergence":
            signals["sell_signals"].append(f"顶背驰信号 @ {div['date']} 价格{div['price']:.2f} - {div['description']}")

    # 三买信号：中枢上移后回踩
    if len(hubs) >= 2:
        prev_hub, last_hub = hubs[-2], hubs[-1]
        if last_hub["zd"] > prev_hub["zg"]:
            if current_price > last_hub["zd"] and last_stroke["direction"] == "up":
                signals["buy_signals"].append(f"三买信号：中枢上移，回踩不破{last_hub['zd']:.2f}")

    return signals


def analyze(code: str, period: str = "day", count: int = 120) -> dict:
    """主分析流程"""
    klines = load_kline(code, period, count)
    if not klines or len(klines) < 10:
        return {"code": code, "error": "K线数据不足(需要至少10根)"}

    merged = merge_klines(klines)
    fractals = find_fractals(merged)
    strokes = build_strokes(fractals, merged)
    hubs = find_hubs(strokes)
    divergences = detect_divergence(strokes, klines)
    signals = generate_signals(strokes, hubs, divergences, klines)

    return {
        "code": code,
        "period": period,
        "kline_count": len(klines),
        "merged_count": len(merged),
        "fractals": fractals[-10:],  # 最近10个分型
        "strokes": strokes[-8:],     # 最近8笔
        "hubs": hubs[-3:],           # 最近3个中枢
        "divergences": divergences[-5:],
        "signals": signals,
    }


def main():
    import io
    if os.name == "nt":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="缠中说禅分析")
    parser.add_argument("--code", required=True, help="股票代码")
    parser.add_argument("--period", default="day", help="K线周期: 5/15/30/60/day/week")
    parser.add_argument("--count", type=int, default=120, help="K线数量")
    args = parser.parse_args()

    result = analyze(args.code, args.period, args.count)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
