#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多因子综合策略回测引擎
融合: 技术指标 + 蜡烛图 + 量价 + 道氏 + 缠论
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from common.kline_loader import load_kline

# 导入各分析模块（直接复用已有逻辑）
_skills_dir = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(_skills_dir, "technical-indicators", "scripts"))
sys.path.insert(0, os.path.join(_skills_dir, "candlestick-analysis", "scripts"))
sys.path.insert(0, os.path.join(_skills_dir, "volume-price-analysis", "scripts"))
sys.path.insert(0, os.path.join(_skills_dir, "dow-theory-analysis", "scripts"))
sys.path.insert(0, os.path.join(_skills_dir, "chanlun-analysis", "scripts"))

import indicators as ind_mod
import candlestick as candle_mod
import volume_price as vp_mod
import dow_theory as dow_mod
import chanlun as chan_mod


# ==================== 信号评分系统 ====================

def score_indicators(klines: list[dict], idx: int) -> tuple[float, list[str]]:
    """技术指标评分 (权重30%)，基于截至idx的K线数据"""
    sub = klines[:idx + 1]
    if len(sub) < 30:
        return 0, []

    signals = []
    score = 0  # -100 ~ +100 range

    # MACD
    macd = ind_mod.calc_macd(sub)
    if macd["signal"] == "bullish":
        score += 30
        signals.append(f"MACD看多: {macd['description']}")
    elif macd["signal"] == "bearish":
        score -= 30
        signals.append(f"MACD看空: {macd['description']}")

    # KDJ
    kdj = ind_mod.calc_kdj(sub)
    if kdj["signal"] == "bullish":
        score += 25
        signals.append(f"KDJ看多: {kdj['description']}")
    elif kdj["signal"] == "bearish":
        score -= 25
        signals.append(f"KDJ看空: {kdj['description']}")

    # RSI
    rsi = ind_mod.calc_rsi(sub)
    if rsi["signal"] == "bullish":
        score += 20
        signals.append(f"RSI看多: {rsi['description']}")
    elif rsi["signal"] == "bearish":
        score -= 20
        signals.append(f"RSI看空: {rsi['description']}")

    # BOLL
    boll = ind_mod.calc_boll(sub)
    if boll["signal"] == "bullish":
        score += 25
        signals.append(f"BOLL看多: {boll['description']}")
    elif boll["signal"] == "bearish":
        score -= 25
        signals.append(f"BOLL看空: {boll['description']}")

    # 归一化到 0~100
    normalized = (score + 100) / 2
    return normalized * 0.30, signals


def score_candlestick(klines: list[dict], idx: int) -> tuple[float, list[str]]:
    """蜡烛图评分 (权重20%)"""
    sub = klines[:idx + 1]
    if len(sub) < 5:
        return 0, []

    signals = []
    score = 0

    # 检测最近3根K线的形态
    single = candle_mod.detect_single_patterns(sub)
    double = candle_mod.detect_double_patterns(sub)
    triple = candle_mod.detect_triple_patterns(sub)

    recent_patterns = [p for p in (single + double + triple) if p["index"] >= len(sub) - 3]

    for p in recent_patterns:
        weight = p["reliability"] * 50
        if p["direction"] == "bullish":
            score += weight
            signals.append(f"蜡烛图看多: {p['name']}(可靠度{p['reliability']})")
        elif p["direction"] == "bearish":
            score -= weight
            signals.append(f"蜡烛图看空: {p['name']}(可靠度{p['reliability']})")

    score = max(-100, min(100, score))
    normalized = (score + 100) / 2
    return normalized * 0.20, signals


def score_volume_price(klines: list[dict], idx: int) -> tuple[float, list[str]]:
    """量价评分 (权重20%)"""
    sub = klines[:idx + 1]
    if len(sub) < 10:
        return 0, []

    signals = []
    score = 0

    # 量价关系
    relations = vp_mod.detect_volume_price_relation(sub)
    if relations:
        last_rel = relations[-1]
        if "缩量下跌" in last_rel["relation"]:
            score += 20
            signals.append("量价: 缩量下跌(抛压减弱)")
        elif "放量上涨" in last_rel["relation"]:
            score += 35
            signals.append("量价: 放量上涨(多头强势)")
        elif "缩量上涨" in last_rel["relation"]:
            score -= 20
            signals.append("量价: 缩量上涨(上涨乏力)")
        elif "放量下跌" in last_rel["relation"]:
            score -= 35
            signals.append("量价: 放量下跌(空头强势)")

    # OBV趋势
    obv = vp_mod.calc_obv(sub)
    obv_trend = vp_mod.analyze_obv_trend(obv)
    if "流入" in obv_trend:
        score += 30
        signals.append(f"量价: {obv_trend}")
    elif "流出" in obv_trend:
        score -= 30
        signals.append(f"量价: {obv_trend}")

    # 放量突破
    breakouts = vp_mod.detect_breakouts(sub)
    recent_bk = [b for b in breakouts if b["index"] >= len(sub) - 2]
    for b in recent_bk:
        if "up" in b["type"]:
            score += 40
            signals.append(f"量价: {b['description']}")
        else:
            score -= 40
            signals.append(f"量价: {b['description']}")

    score = max(-100, min(100, score))
    normalized = (score + 100) / 2
    return normalized * 0.20, signals


def score_dow_theory(klines: list[dict], idx: int) -> tuple[float, list[str]]:
    """道氏理论评分 (权重20%)"""
    sub = klines[:idx + 1]
    if len(sub) < 20:
        return 0, []

    signals = []
    score = 0

    highs, lows = dow_mod.find_swing_points(sub, window=3)
    primary = dow_mod.determine_primary_trend(highs, lows)

    if primary["direction"] == "uptrend":
        score += 40 * primary["strength"]
        signals.append(f"道氏: {primary['description']}")
    elif primary["direction"] == "downtrend":
        score -= 40 * primary["strength"]
        signals.append(f"道氏: {primary['description']}")

    # 均线排列
    ma_info = dow_mod.analyze_ma_alignment(sub)
    if "多头" in ma_info["alignment"]:
        score += 30
        signals.append(f"道氏: {ma_info['alignment']}")
    elif "空头" in ma_info["alignment"]:
        score -= 30
        signals.append(f"道氏: {ma_info['alignment']}")

    if ma_info["cross"]:
        if "金叉" in ma_info["cross"]:
            score += 20
            signals.append(f"道氏: {ma_info['cross']}")
        elif "死叉" in ma_info["cross"]:
            score -= 20
            signals.append(f"道氏: {ma_info['cross']}")

    score = max(-100, min(100, score))
    normalized = (score + 100) / 2
    return normalized * 0.20, signals


def score_chanlun(klines: list[dict], idx: int) -> tuple[float, list[str]]:
    """缠论评分 (权重10%)"""
    sub = klines[:idx + 1]
    if len(sub) < 15:
        return 0, []

    signals = []
    score = 0

    merged = chan_mod.merge_klines(sub)
    fractals = chan_mod.find_fractals(merged)
    strokes = chan_mod.build_strokes(fractals, merged)
    hubs = chan_mod.find_hubs(strokes)
    divergences = chan_mod.detect_divergence(strokes, sub)

    # 最近背驰
    recent_div = [d for d in divergences if d["index"] >= len(sub) - 5]
    for d in recent_div:
        if d["type"] == "bottom_divergence":
            score += 50
            signals.append(f"缠论: 底背驰信号")
        elif d["type"] == "top_divergence":
            score -= 50
            signals.append(f"缠论: 顶背驰信号")

    # 中枢位置
    if hubs and strokes:
        last_hub = hubs[-1]
        current_price = sub[-1]["close"]
        if current_price > last_hub["zg"]:
            score += 30
            signals.append(f"缠论: 价格在中枢上方(强势)")
        elif current_price < last_hub["zd"]:
            score -= 30
            signals.append(f"缠论: 价格在中枢下方(弱势)")

    score = max(-100, min(100, score))
    normalized = (score + 100) / 2
    return normalized * 0.10, signals


# ==================== ATR止损止盈 ====================

def calc_atr_at(klines: list[dict], idx: int, period: int = 14) -> float:
    """计算截至idx位置的ATR"""
    if idx < period:
        return 0
    tr_list = []
    for i in range(max(1, idx - period + 1), idx + 1):
        h, l, pc = klines[i]["high"], klines[i]["low"], klines[i - 1]["close"]
        tr_list.append(max(h - l, abs(h - pc), abs(l - pc)))
    return sum(tr_list) / len(tr_list) if tr_list else 0


# ==================== 回测引擎 ====================

def run_backtest(code: str, days: int = 60, capital: float = 100000.0) -> dict:
    """运行回测"""
    # 多取数据用于指标预热(前60根用于计算指标,后days根用于回测)
    warmup = 60
    total_needed = days + warmup
    klines = load_kline(code, "day", total_needed)

    if not klines or len(klines) < warmup + 10:
        return {"code": code, "error": f"数据不足(获取到{len(klines) if klines else 0}根, 需要至少{warmup + 10}根)"}

    # 回测区间
    bt_start = warmup
    bt_end = len(klines)

    # 状态变量
    position = 0        # 持仓数量(股)
    cash = capital      # 现金
    entry_price = 0     # 入场价
    stop_loss = 0       # 止损价
    take_profit = 0     # 止盈价
    trades = []         # 交易记录
    daily_equity = []   # 每日权益
    signals_log = []    # 信号日志

    for i in range(bt_start, bt_end):
        date = klines[i].get("date", f"day_{i}")
        price = klines[i]["close"]
        high = klines[i]["high"]
        low = klines[i]["low"]

        # 计算多因子得分
        s1, sig1 = score_indicators(klines, i)
        s2, sig2 = score_candlestick(klines, i)
        s3, sig3 = score_volume_price(klines, i)
        s4, sig4 = score_dow_theory(klines, i)
        s5, sig5 = score_chanlun(klines, i)

        total_score = s1 + s2 + s3 + s4 + s5
        all_signals = sig1 + sig2 + sig3 + sig4 + sig5

        # 记录信号
        signals_log.append({
            "date": date,
            "price": price,
            "score": round(total_score, 1),
            "components": {
                "indicators": round(s1, 1),
                "candlestick": round(s2, 1),
                "volume_price": round(s3, 1),
                "dow_theory": round(s4, 1),
                "chanlun": round(s5, 1),
            },
            "signals": all_signals[:3],  # 只保留前3个信号描述
        })

        # 持仓中 - 检查止损止盈
        if position > 0:
            # 止损检查(用最低价)
            if low <= stop_loss:
                sell_price = stop_loss
                profit = (sell_price - entry_price) * position
                profit_pct = (sell_price - entry_price) / entry_price * 100
                cash += position * sell_price
                trades.append({
                    "type": "sell",
                    "reason": "止损",
                    "date": date,
                    "price": round(sell_price, 2),
                    "shares": position,
                    "profit": round(profit, 2),
                    "profit_pct": round(profit_pct, 2),
                    "score": round(total_score, 1),
                })
                position = 0
                entry_price = 0
            # 止盈检查(用最高价)
            elif high >= take_profit:
                sell_price = take_profit
                profit = (sell_price - entry_price) * position
                profit_pct = (sell_price - entry_price) / entry_price * 100
                cash += position * sell_price
                trades.append({
                    "type": "sell",
                    "reason": "止盈",
                    "date": date,
                    "price": round(sell_price, 2),
                    "shares": position,
                    "profit": round(profit, 2),
                    "profit_pct": round(profit_pct, 2),
                    "score": round(total_score, 1),
                })
                position = 0
                entry_price = 0
            # 信号平仓
            elif total_score <= 30:
                sell_price = price
                profit = (sell_price - entry_price) * position
                profit_pct = (sell_price - entry_price) / entry_price * 100
                cash += position * sell_price
                trades.append({
                    "type": "sell",
                    "reason": "信号平仓(得分≤30)",
                    "date": date,
                    "price": round(sell_price, 2),
                    "shares": position,
                    "profit": round(profit, 2),
                    "profit_pct": round(profit_pct, 2),
                    "score": round(total_score, 1),
                })
                position = 0
                entry_price = 0

        # 空仓 - 检查开仓条件
        elif total_score >= 60:
            atr = calc_atr_at(klines, i)
            if atr > 0:
                entry_price = price
                stop_loss = price - 2 * atr
                take_profit = price + 4 * atr
                position = int(cash / price)  # 全仓买入
                if position > 0:
                    cash -= position * price
                    trades.append({
                        "type": "buy",
                        "reason": f"多因子得分{total_score:.1f}≥60",
                        "date": date,
                        "price": round(price, 2),
                        "shares": position,
                        "stop_loss": round(stop_loss, 2),
                        "take_profit": round(take_profit, 2),
                        "score": round(total_score, 1),
                        "top_signals": all_signals[:3],
                    })

        # 每日权益
        equity = cash + position * price
        daily_equity.append({
            "date": date,
            "equity": round(equity, 2),
            "position": position,
            "price": price,
            "score": round(total_score, 1),
        })

    # 未平仓强制平仓
    if position > 0:
        final_price = klines[-1]["close"]
        profit = (final_price - entry_price) * position
        profit_pct = (final_price - entry_price) / entry_price * 100
        cash += position * final_price
        trades.append({
            "type": "sell",
            "reason": "回测结束强制平仓",
            "date": klines[-1].get("date", "end"),
            "price": round(final_price, 2),
            "shares": position,
            "profit": round(profit, 2),
            "profit_pct": round(profit_pct, 2),
        })
        position = 0

    # 计算指标
    metrics = calc_metrics(trades, daily_equity, capital)

    return {
        "code": code,
        "backtest_period": f"{klines[bt_start].get('date', '')} ~ {klines[-1].get('date', '')}",
        "kline_count": bt_end - bt_start,
        "initial_capital": capital,
        "metrics": metrics,
        "trades": trades,
        "daily_equity_summary": {
            "start": daily_equity[0] if daily_equity else {},
            "end": daily_equity[-1] if daily_equity else {},
            "max": max(daily_equity, key=lambda x: x["equity"]) if daily_equity else {},
            "min": min(daily_equity, key=lambda x: x["equity"]) if daily_equity else {},
        },
        "signals_log_sample": signals_log[-5:],  # 最后5天信号
    }


def calc_metrics(trades: list[dict], daily_equity: list[dict], capital: float) -> dict:
    """计算回测性能指标"""
    if not daily_equity:
        return {}

    final_equity = daily_equity[-1]["equity"]
    total_return = (final_equity - capital) / capital * 100

    # 最大回撤
    peak = capital
    max_drawdown = 0
    for d in daily_equity:
        peak = max(peak, d["equity"])
        dd = (peak - d["equity"]) / peak * 100
        max_drawdown = max(max_drawdown, dd)

    # 交易统计
    sell_trades = [t for t in trades if t["type"] == "sell"]
    win_trades = [t for t in sell_trades if t.get("profit", 0) > 0]
    loss_trades = [t for t in sell_trades if t.get("profit", 0) <= 0]

    win_rate = len(win_trades) / len(sell_trades) * 100 if sell_trades else 0
    avg_win = sum(t["profit"] for t in win_trades) / len(win_trades) if win_trades else 0
    avg_loss = sum(t["profit"] for t in loss_trades) / len(loss_trades) if loss_trades else 0
    profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else float("inf")

    # 年化收益(假设250交易日)
    trading_days = len(daily_equity)
    annual_return = total_return * (250 / trading_days) if trading_days > 0 else 0

    # 买入持有对比
    if daily_equity:
        first_price = daily_equity[0]["price"]
        last_price = daily_equity[-1]["price"]
        buy_hold_return = (last_price - first_price) / first_price * 100
    else:
        buy_hold_return = 0

    return {
        "total_return_pct": round(total_return, 2),
        "annual_return_pct": round(annual_return, 2),
        "max_drawdown_pct": round(max_drawdown, 2),
        "total_trades": len(sell_trades),
        "win_trades": len(win_trades),
        "loss_trades": len(loss_trades),
        "win_rate_pct": round(win_rate, 1),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "profit_factor": round(profit_factor, 2) if profit_factor != float("inf") else "∞",
        "final_equity": round(final_equity, 2),
        "buy_hold_return_pct": round(buy_hold_return, 2),
        "excess_return_pct": round(total_return - buy_hold_return, 2),
        "trading_days": trading_days,
    }


def main():
    import io
    if os.name == "nt":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="多因子策略回测")
    parser.add_argument("--code", required=True, help="股票代码")
    parser.add_argument("--days", type=int, default=60, help="回测天数")
    parser.add_argument("--capital", type=float, default=100000, help="初始资金")
    args = parser.parse_args()

    result = run_backtest(args.code, args.days, args.capital)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
