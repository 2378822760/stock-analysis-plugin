#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
量价分析引擎
分析量价关系、OBV、量价背离、放量突破等
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from common.kline_loader import load_kline


def calc_ma(values: list[float], period: int) -> list[float]:
    """计算移动平均"""
    result = []
    for i in range(len(values)):
        if i < period - 1:
            result.append(None)
        else:
            result.append(sum(values[i - period + 1:i + 1]) / period)
    return result


def calc_obv(klines: list[dict]) -> list[float]:
    """计算 OBV (On Balance Volume)"""
    obv = [0.0]
    for i in range(1, len(klines)):
        if klines[i]["close"] > klines[i - 1]["close"]:
            obv.append(obv[-1] + klines[i]["volume"])
        elif klines[i]["close"] < klines[i - 1]["close"]:
            obv.append(obv[-1] - klines[i]["volume"])
        else:
            obv.append(obv[-1])
    return obv


def calc_volume_ratio(klines: list[dict], index: int, period: int = 5) -> float:
    """计算量比"""
    if index < period:
        return 1.0
    avg_vol = sum(k["volume"] for k in klines[index - period:index]) / period
    if avg_vol == 0:
        return 0
    return klines[index]["volume"] / avg_vol


def detect_volume_price_relation(klines: list[dict]) -> list[dict]:
    """逐日判断量价关系"""
    relations = []
    volumes = [k["volume"] for k in klines]
    vol_ma5 = calc_ma(volumes, 5)

    for i in range(1, len(klines)):
        if vol_ma5[i] is None or vol_ma5[i] == 0:
            continue

        price_change = klines[i]["close"] - klines[i - 1]["close"]
        vol_ratio = klines[i]["volume"] / vol_ma5[i]

        if price_change > 0 and vol_ratio > 1.5:
            rel = "价涨量增(放量上涨)"
        elif price_change > 0 and vol_ratio < 0.7:
            rel = "价涨量缩(缩量上涨)"
        elif price_change < 0 and vol_ratio > 1.5:
            rel = "价跌量增(放量下跌)"
        elif price_change < 0 and vol_ratio < 0.7:
            rel = "价跌量缩(缩量下跌)"
        elif abs(price_change) / klines[i - 1]["close"] < 0.005:
            rel = "横盘整理"
        else:
            rel = "量价正常"

        relations.append({
            "index": i,
            "date": klines[i].get("date", ""),
            "relation": rel,
            "volume_ratio": round(vol_ratio, 2),
            "price_change_pct": round(price_change / klines[i - 1]["close"] * 100, 2),
        })

    return relations


def detect_divergences(klines: list[dict], lookback: int = 20) -> list[dict]:
    """检测量价背离"""
    divergences = []
    if len(klines) < lookback:
        return divergences

    for i in range(lookback, len(klines)):
        window = klines[i - lookback:i + 1]

        # 找区间内价格高点
        max_price_idx = max(range(len(window)), key=lambda x: window[x]["high"])
        # 找区间内成交量高点
        max_vol_idx = max(range(len(window)), key=lambda x: window[x]["volume"])

        # 顶背离：价格创新高但量能未创新高
        if max_price_idx == len(window) - 1:  # 当前是价格高点
            recent_vol = window[-1]["volume"]
            max_vol = max(w["volume"] for w in window[:-1])
            if recent_vol < max_vol * 0.7:
                divergences.append({
                    "index": i,
                    "date": klines[i].get("date", ""),
                    "type": "top_divergence",
                    "description": "价格创区间新高但量能萎缩",
                    "price": klines[i]["high"],
                    "volume_ratio": round(recent_vol / max_vol, 2),
                })

        # 底背离：价格创新低但量能萎缩（惜售）
        min_price_idx = min(range(len(window)), key=lambda x: window[x]["low"])
        if min_price_idx == len(window) - 1:
            recent_vol = window[-1]["volume"]
            # 前期下跌时的平均量
            prev_down_vols = [w["volume"] for w in window[:-1] if w["close"] < w["open"]]
            if prev_down_vols:
                avg_down_vol = sum(prev_down_vols) / len(prev_down_vols)
                if recent_vol < avg_down_vol * 0.6:
                    divergences.append({
                        "index": i,
                        "date": klines[i].get("date", ""),
                        "type": "bottom_divergence",
                        "description": "价格创新低但抛压衰减(惜售)",
                        "price": klines[i]["low"],
                        "volume_ratio": round(recent_vol / avg_down_vol, 2),
                    })

    return divergences


def detect_breakouts(klines: list[dict]) -> list[dict]:
    """检测放量突破"""
    breakouts = []
    if len(klines) < 20:
        return breakouts

    for i in range(20, len(klines)):
        vol_ratio = calc_volume_ratio(klines, i, 5)
        if vol_ratio < 2.0:
            continue

        # 检查是否突破前20日高点
        prev_high = max(k["high"] for k in klines[i - 20:i])
        prev_low = min(k["low"] for k in klines[i - 20:i])

        if klines[i]["close"] > prev_high:
            breakouts.append({
                "index": i,
                "date": klines[i].get("date", ""),
                "type": "volume_breakout_up",
                "description": f"放量突破前20日高点{prev_high:.2f}",
                "volume_ratio": round(vol_ratio, 2),
                "price": klines[i]["close"],
            })
        elif klines[i]["close"] < prev_low:
            breakouts.append({
                "index": i,
                "date": klines[i].get("date", ""),
                "type": "volume_breakdown",
                "description": f"放量跌破前20日低点{prev_low:.2f}",
                "volume_ratio": round(vol_ratio, 2),
                "price": klines[i]["close"],
            })

    return breakouts


def analyze_obv_trend(obv: list[float], period: int = 10) -> str:
    """分析OBV趋势"""
    if len(obv) < period:
        return "数据不足"
    recent = obv[-period:]
    if recent[-1] > recent[0] * 1.05:
        return "OBV上升趋势(资金持续流入)"
    elif recent[-1] < recent[0] * 0.95:
        return "OBV下降趋势(资金持续流出)"
    return "OBV横盘(多空平衡)"


def generate_signals(relations: list[dict], divergences: list[dict],
                     breakouts: list[dict], obv_trend: str, klines: list[dict]) -> dict:
    """生成交易信号"""
    signals = {"buy": [], "sell": [], "summary": ""}

    # 最近的量价关系
    if relations:
        last_rel = relations[-1]
        if "缩量下跌" in last_rel["relation"]:
            signals["buy"].append(f"缩量下跌(量比{last_rel['volume_ratio']}), 抛压减弱")
        elif "放量上涨" in last_rel["relation"]:
            signals["buy"].append(f"放量上涨(量比{last_rel['volume_ratio']}), 多头强势")
        elif "缩量上涨" in last_rel["relation"]:
            signals["sell"].append(f"缩量上涨(量比{last_rel['volume_ratio']}), 上涨乏力")
        elif "放量下跌" in last_rel["relation"]:
            signals["sell"].append(f"放量下跌(量比{last_rel['volume_ratio']}), 空头强势")

    # 近期背离
    recent_divs = [d for d in divergences if d["index"] >= len(klines) - 5]
    for d in recent_divs:
        if d["type"] == "top_divergence":
            signals["sell"].append(f"顶背离 @ {d['date']}: {d['description']}")
        elif d["type"] == "bottom_divergence":
            signals["buy"].append(f"底背离 @ {d['date']}: {d['description']}")

    # 近期突破
    recent_bk = [b for b in breakouts if b["index"] >= len(klines) - 3]
    for b in recent_bk:
        if "up" in b["type"]:
            signals["buy"].append(f"放量突破 @ {b['date']}: {b['description']}")
        else:
            signals["sell"].append(f"放量跌破 @ {b['date']}: {b['description']}")

    # OBV
    if "流入" in obv_trend:
        signals["buy"].append(obv_trend)
    elif "流出" in obv_trend:
        signals["sell"].append(obv_trend)

    # 综合判断
    buy_score = len(signals["buy"])
    sell_score = len(signals["sell"])
    if buy_score > sell_score:
        signals["summary"] = f"量价分析偏多({buy_score}个看多信号 vs {sell_score}个看空信号)"
    elif sell_score > buy_score:
        signals["summary"] = f"量价分析偏空({sell_score}个看空信号 vs {buy_score}个看多信号)"
    else:
        signals["summary"] = "量价信号中性，多空平衡"

    return signals


def analyze(code: str, period: str = "day", count: int = 60) -> dict:
    klines = load_kline(code, period, count)
    if not klines or len(klines) < 10:
        return {"code": code, "error": "K线数据不足"}

    relations = detect_volume_price_relation(klines)
    divergences = detect_divergences(klines)
    breakouts = detect_breakouts(klines)
    obv = calc_obv(klines)
    obv_trend = analyze_obv_trend(obv)
    signals = generate_signals(relations, divergences, breakouts, obv_trend, klines)

    # 量能统计
    volumes = [k["volume"] for k in klines]
    vol_ma5 = calc_ma(volumes, 5)
    vol_ma10 = calc_ma(volumes, 10)

    return {
        "code": code,
        "period": period,
        "kline_count": len(klines),
        "current_volume": klines[-1]["volume"],
        "vol_ma5": round(vol_ma5[-1]) if vol_ma5[-1] else 0,
        "vol_ma10": round(vol_ma10[-1]) if vol_ma10[-1] else 0,
        "current_vol_ratio": round(calc_volume_ratio(klines, len(klines) - 1), 2),
        "obv_trend": obv_trend,
        "recent_relations": relations[-5:],
        "divergences": divergences[-5:],
        "breakouts": breakouts[-3:],
        "signals": signals,
    }


def main():
    import io
    if os.name == "nt":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="量价分析")
    parser.add_argument("--code", required=True, help="股票代码")
    parser.add_argument("--period", default="day", help="K线周期")
    parser.add_argument("--count", type=int, default=60, help="K线数量")
    args = parser.parse_args()

    result = analyze(args.code, args.period, args.count)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
