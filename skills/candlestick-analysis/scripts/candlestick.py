#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日本蜡烛图技术分析引擎
识别经典K线形态：单根、双根、三根组合形态
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from common.kline_loader import load_kline


def body(k: dict) -> float:
    return abs(k["close"] - k["open"])


def upper_shadow(k: dict) -> float:
    return k["high"] - max(k["close"], k["open"])


def lower_shadow(k: dict) -> float:
    return min(k["close"], k["open"]) - k["low"]


def total_range(k: dict) -> float:
    return k["high"] - k["low"]


def is_bullish(k: dict) -> bool:
    return k["close"] > k["open"]


def is_bearish(k: dict) -> bool:
    return k["close"] < k["open"]


def detect_single_patterns(klines: list[dict]) -> list[dict]:
    """检测单根K线形态"""
    patterns = []
    for i in range(1, len(klines)):
        k = klines[i]
        prev = klines[i - 1]
        tr = total_range(k)
        if tr == 0:
            continue
        bd = body(k)
        us = upper_shadow(k)
        ls = lower_shadow(k)
        body_ratio = bd / tr

        # 十字星 (Doji)
        if body_ratio < 0.1:
            pattern_type = "doji"
            name = "十字星"
            if us > 2 * bd and ls < bd:
                pattern_type = "gravestone_doji"
                name = "墓碑十字"
            elif ls > 2 * bd and us < bd:
                pattern_type = "dragonfly_doji"
                name = "蜻蜓十字"
            patterns.append(_pattern(i, k, pattern_type, name, "neutral", 0.6))
            continue

        # 锤子线 / 上吊线 (Hammer / Hanging Man)
        if ls >= 2 * bd and us <= bd * 0.3:
            if _in_downtrend(klines, i):
                patterns.append(_pattern(i, k, "hammer", "锤子线", "bullish", 0.75))
            elif _in_uptrend(klines, i):
                patterns.append(_pattern(i, k, "hanging_man", "上吊线", "bearish", 0.65))

        # 射击之星 / 倒锤子 (Shooting Star / Inverted Hammer)
        if us >= 2 * bd and ls <= bd * 0.3:
            if _in_uptrend(klines, i):
                patterns.append(_pattern(i, k, "shooting_star", "射击之星", "bearish", 0.7))
            elif _in_downtrend(klines, i):
                patterns.append(_pattern(i, k, "inverted_hammer", "倒锤子", "bullish", 0.6))

        # 大阳线 / 大阴线 (Marubozu)
        if body_ratio > 0.8:
            if is_bullish(k):
                patterns.append(_pattern(i, k, "bullish_marubozu", "大阳线", "bullish", 0.6))
            else:
                patterns.append(_pattern(i, k, "bearish_marubozu", "大阴线", "bearish", 0.6))

    return patterns


def detect_double_patterns(klines: list[dict]) -> list[dict]:
    """检测双根K线形态"""
    patterns = []
    for i in range(1, len(klines)):
        curr = klines[i]
        prev = klines[i - 1]
        if total_range(curr) == 0 or total_range(prev) == 0:
            continue

        # 看涨吞没 (Bullish Engulfing)
        if (is_bearish(prev) and is_bullish(curr) and
                curr["open"] <= prev["close"] and curr["close"] >= prev["open"] and
                body(curr) > body(prev)):
            if _in_downtrend(klines, i):
                patterns.append(_pattern(i, curr, "bullish_engulfing", "看涨吞没", "bullish", 0.8))

        # 看跌吞没 (Bearish Engulfing)
        if (is_bullish(prev) and is_bearish(curr) and
                curr["open"] >= prev["close"] and curr["close"] <= prev["open"] and
                body(curr) > body(prev)):
            if _in_uptrend(klines, i):
                patterns.append(_pattern(i, curr, "bearish_engulfing", "看跌吞没", "bearish", 0.8))

        # 刺透形态 (Piercing Line)
        if (is_bearish(prev) and is_bullish(curr) and
                curr["open"] < prev["low"] and
                curr["close"] > (prev["open"] + prev["close"]) / 2 and
                curr["close"] < prev["open"]):
            patterns.append(_pattern(i, curr, "piercing_line", "刺透形态", "bullish", 0.7))

        # 乌云盖顶 (Dark Cloud Cover)
        if (is_bullish(prev) and is_bearish(curr) and
                curr["open"] > prev["high"] and
                curr["close"] < (prev["open"] + prev["close"]) / 2 and
                curr["close"] > prev["open"]):
            patterns.append(_pattern(i, curr, "dark_cloud", "乌云盖顶", "bearish", 0.7))

        # 看涨孕线 (Bullish Harami)
        if (is_bearish(prev) and is_bullish(curr) and
                curr["open"] > prev["close"] and curr["close"] < prev["open"] and
                body(curr) < body(prev) * 0.5):
            patterns.append(_pattern(i, curr, "bullish_harami", "看涨孕线", "bullish", 0.6))

        # 看跌孕线 (Bearish Harami)
        if (is_bullish(prev) and is_bearish(curr) and
                curr["open"] < prev["close"] and curr["close"] > prev["open"] and
                body(curr) < body(prev) * 0.5):
            patterns.append(_pattern(i, curr, "bearish_harami", "看跌孕线", "bearish", 0.6))

    return patterns


def detect_triple_patterns(klines: list[dict]) -> list[dict]:
    """检测三根K线形态"""
    patterns = []
    for i in range(2, len(klines)):
        k1, k2, k3 = klines[i - 2], klines[i - 1], klines[i]
        if total_range(k1) == 0 or total_range(k3) == 0:
            continue

        # 启明星 (Morning Star)
        if (is_bearish(k1) and body(k1) > total_range(k1) * 0.5 and
                body(k2) < body(k1) * 0.3 and
                is_bullish(k3) and body(k3) > total_range(k3) * 0.5 and
                k3["close"] > (k1["open"] + k1["close"]) / 2):
            patterns.append(_pattern(i, k3, "morning_star", "启明星", "bullish", 0.85))

        # 黄昏星 (Evening Star)
        if (is_bullish(k1) and body(k1) > total_range(k1) * 0.5 and
                body(k2) < body(k1) * 0.3 and
                is_bearish(k3) and body(k3) > total_range(k3) * 0.5 and
                k3["close"] < (k1["open"] + k1["close"]) / 2):
            patterns.append(_pattern(i, k3, "evening_star", "黄昏星", "bearish", 0.85))

        # 红三兵 (Three White Soldiers)
        if (is_bullish(k1) and is_bullish(k2) and is_bullish(k3) and
                k2["close"] > k1["close"] and k3["close"] > k2["close"] and
                k2["open"] > k1["open"] and k3["open"] > k2["open"] and
                body(k1) > total_range(k1) * 0.5 and
                body(k2) > total_range(k2) * 0.5 and
                body(k3) > total_range(k3) * 0.5):
            patterns.append(_pattern(i, k3, "three_white_soldiers", "红三兵", "bullish", 0.8))

        # 三只乌鸦 (Three Black Crows)
        if (is_bearish(k1) and is_bearish(k2) and is_bearish(k3) and
                k2["close"] < k1["close"] and k3["close"] < k2["close"] and
                k2["open"] < k1["open"] and k3["open"] < k2["open"] and
                body(k1) > total_range(k1) * 0.5 and
                body(k2) > total_range(k2) * 0.5 and
                body(k3) > total_range(k3) * 0.5):
            patterns.append(_pattern(i, k3, "three_black_crows", "三只乌鸦", "bearish", 0.8))

    return patterns


def _pattern(index: int, k: dict, ptype: str, name: str, direction: str, reliability: float) -> dict:
    return {
        "index": index,
        "date": k.get("date", ""),
        "type": ptype,
        "name": name,
        "direction": direction,
        "reliability": reliability,
        "price": k.get("close", 0),
    }


def _in_uptrend(klines: list[dict], index: int, lookback: int = 5) -> bool:
    if index < lookback:
        return False
    start = klines[index - lookback]["close"]
    end = klines[index - 1]["close"]
    return end > start * 1.02


def _in_downtrend(klines: list[dict], index: int, lookback: int = 5) -> bool:
    if index < lookback:
        return False
    start = klines[index - lookback]["close"]
    end = klines[index - 1]["close"]
    return end < start * 0.98


def analyze(code: str, period: str = "day", count: int = 60) -> dict:
    klines = load_kline(code, period, count)
    if not klines or len(klines) < 5:
        return {"code": code, "error": "K线数据不足"}

    all_patterns = []
    all_patterns.extend(detect_single_patterns(klines))
    all_patterns.extend(detect_double_patterns(klines))
    all_patterns.extend(detect_triple_patterns(klines))

    all_patterns.sort(key=lambda x: x["index"])

    # 最近5根K线的活跃信号
    threshold = len(klines) - 5
    recent = [p for p in all_patterns if p["index"] >= threshold]

    # 综合研判
    recent_bullish = [p for p in recent if p["direction"] == "bullish"]
    recent_bearish = [p for p in recent if p["direction"] == "bearish"]

    if recent_bullish and not recent_bearish:
        summary = "近期出现看涨形态，关注买入机会"
    elif recent_bearish and not recent_bullish:
        summary = "近期出现看跌形态，注意风险"
    elif recent_bullish and recent_bearish:
        summary = "多空信号交织，建议观望等待方向明确"
    else:
        summary = "近期无明显K线形态信号"

    return {
        "code": code,
        "period": period,
        "kline_count": len(klines),
        "total_patterns": len(all_patterns),
        "patterns": all_patterns[-15:],  # 最近15个形态
        "recent_signals": recent,
        "summary": summary,
    }


def main():
    import io
    if os.name == "nt":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="日本蜡烛图形态分析")
    parser.add_argument("--code", required=True, help="股票代码")
    parser.add_argument("--period", default="day", help="K线周期")
    parser.add_argument("--count", type=int, default=60, help="K线数量")
    args = parser.parse_args()

    result = analyze(args.code, args.period, args.count)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
