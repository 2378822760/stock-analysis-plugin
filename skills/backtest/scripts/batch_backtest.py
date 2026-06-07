#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量回测引擎 - 随机选取A股进行多标的回测
"""

import argparse
import json
import random
import sys
import os
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backtest_engine import run_backtest

# A股常见活跃股票池(沪深300+中证500部分成分股)
STOCK_POOL = [
    # 上证主板
    "sh600000", "sh600009", "sh600010", "sh600011", "sh600015", "sh600016",
    "sh600018", "sh600019", "sh600025", "sh600028", "sh600029", "sh600030",
    "sh600031", "sh600036", "sh600048", "sh600050", "sh600061", "sh600066",
    "sh600068", "sh600085", "sh600089", "sh600100", "sh600104", "sh600109",
    "sh600111", "sh600115", "sh600118", "sh600132", "sh600143", "sh600150",
    "sh600153", "sh600160", "sh600166", "sh600170", "sh600176", "sh600183",
    "sh600188", "sh600196", "sh600219", "sh600233", "sh600271", "sh600276",
    "sh600297", "sh600298", "sh600309", "sh600332", "sh600340", "sh600346",
    "sh600352", "sh600362", "sh600369", "sh600372", "sh600383", "sh600390",
    "sh600406", "sh600426", "sh600436", "sh600438", "sh600460", "sh600487",
    "sh600489", "sh600498", "sh600516", "sh600519", "sh600522", "sh600536",
    "sh600547", "sh600570", "sh600584", "sh600585", "sh600588", "sh600600",
    "sh600606", "sh600660", "sh600674", "sh600690", "sh600703", "sh600733",
    "sh600741", "sh600745", "sh600760", "sh600795", "sh600809", "sh600837",
    "sh600845", "sh600862", "sh600867", "sh600872", "sh600886", "sh600893",
    "sh600900", "sh600905", "sh600918", "sh600919", "sh600926", "sh600938",
    "sh600941", "sh600958", "sh600989", "sh600999", "sh601006", "sh601009",
    "sh601012", "sh601021", "sh601066", "sh601077", "sh601088", "sh601100",
    "sh601108", "sh601111", "sh601117", "sh601138", "sh601155", "sh601162",
    "sh601166", "sh601169", "sh601186", "sh601211", "sh601216", "sh601225",
    "sh601228", "sh601229", "sh601231", "sh601236", "sh601238", "sh601288",
    "sh601318", "sh601319", "sh601328", "sh601336", "sh601360", "sh601377",
    "sh601390", "sh601398", "sh601456", "sh601555", "sh601577", "sh601600",
    "sh601601", "sh601607", "sh601618", "sh601628", "sh601633", "sh601658",
    "sh601668", "sh601669", "sh601688", "sh601689", "sh601698", "sh601699",
    "sh601728", "sh601766", "sh601788", "sh601800", "sh601816", "sh601818",
    "sh601828", "sh601838", "sh601857", "sh601858", "sh601865", "sh601868",
    "sh601872", "sh601877", "sh601878", "sh601880", "sh601881", "sh601882",
    "sh601888", "sh601899", "sh601901", "sh601916", "sh601919", "sh601933",
    "sh601939", "sh601966", "sh601985", "sh601988", "sh601989", "sh601995",
    "sh601998", "sh603019", "sh603056", "sh603160", "sh603195", "sh603259",
    "sh603260", "sh603288", "sh603290", "sh603345", "sh603369", "sh603392",
    "sh603486", "sh603501", "sh603565", "sh603568", "sh603583", "sh603605",
    "sh603613", "sh603658", "sh603659", "sh603799", "sh603806", "sh603816",
    "sh603833", "sh603882", "sh603885", "sh603893", "sh603899", "sh603986",
    # 深证主板
    "sz000001", "sz000002", "sz000063", "sz000066", "sz000069", "sz000100",
    "sz000157", "sz000166", "sz000301", "sz000333", "sz000338", "sz000401",
    "sz000408", "sz000425", "sz000538", "sz000568", "sz000596", "sz000625",
    "sz000651", "sz000661", "sz000703", "sz000708", "sz000725", "sz000728",
    "sz000768", "sz000776", "sz000783", "sz000786", "sz000800", "sz000858",
    "sz000876", "sz000895", "sz000938", "sz000960", "sz000963", "sz000977",
    "sz000983", "sz002001", "sz002007", "sz002008", "sz002010", "sz002024",
    "sz002027", "sz002032", "sz002044", "sz002049", "sz002050", "sz002056",
    "sz002064", "sz002074", "sz002081", "sz002120", "sz002127", "sz002128",
    "sz002129", "sz002142", "sz002152", "sz002153", "sz002157", "sz002179",
    "sz002180", "sz002202", "sz002230", "sz002236", "sz002241", "sz002252",
    "sz002271", "sz002304", "sz002311", "sz002340", "sz002352", "sz002371",
    "sz002385", "sz002410", "sz002414", "sz002415", "sz002422", "sz002459",
    "sz002460", "sz002466", "sz002475", "sz002493", "sz002555", "sz002568",
    "sz002594", "sz002601", "sz002602", "sz002607", "sz002624", "sz002648",
    "sz002709", "sz002714", "sz002736", "sz002812", "sz002821", "sz002832",
    "sz002841", "sz002850", "sz002867", "sz002916", "sz002938", "sz002939",
    "sz002945", "sz002958", "sz002966",
    # 创业板
    "sz300003", "sz300012", "sz300014", "sz300015", "sz300033", "sz300059",
    "sz300124", "sz300142", "sz300144", "sz300146", "sz300166", "sz300168",
    "sz300207", "sz300223", "sz300274", "sz300308", "sz300347", "sz300357",
    "sz300363", "sz300394", "sz300408", "sz300413", "sz300433", "sz300450",
    "sz300454", "sz300457", "sz300459", "sz300474", "sz300496", "sz300498",
    "sz300529", "sz300558", "sz300568", "sz300595", "sz300601", "sz300628",
    "sz300661", "sz300676", "sz300699", "sz300724", "sz300750", "sz300751",
    "sz300759", "sz300760", "sz300763", "sz300769", "sz300782", "sz300832",
    "sz300861", "sz300866", "sz300888", "sz300896", "sz300919", "sz300957",
    "sz300979", "sz300999",
]


def batch_backtest(n: int = 100, days: int = 180, capital: float = 100000.0, seed: int = None) -> dict:
    """批量回测"""
    if seed is not None:
        random.seed(seed)

    selected = random.sample(STOCK_POOL, min(n, len(STOCK_POOL)))

    results = []
    success_count = 0
    fail_count = 0

    for i, code in enumerate(selected):
        sys.stderr.write(f"\r[{i+1}/{len(selected)}] {code} ...")
        sys.stderr.flush()

        try:
            result = run_backtest(code, days, capital)
            if "error" in result:
                fail_count += 1
                continue

            metrics = result.get("metrics", {})
            results.append({
                "code": code,
                "total_return_pct": metrics.get("total_return_pct", 0),
                "max_drawdown_pct": metrics.get("max_drawdown_pct", 0),
                "win_rate_pct": metrics.get("win_rate_pct", 0),
                "total_trades": metrics.get("total_trades", 0),
                "profit_factor": metrics.get("profit_factor", 0),
                "buy_hold_return_pct": metrics.get("buy_hold_return_pct", 0),
                "excess_return_pct": metrics.get("excess_return_pct", 0),
                "annual_return_pct": metrics.get("annual_return_pct", 0),
            })
            success_count += 1
        except Exception as e:
            fail_count += 1
            continue

        # 避免API限频
        if (i + 1) % 10 == 0:
            time.sleep(1)

    sys.stderr.write("\n")

    if not results:
        return {"error": "所有标的回测均失败"}

    # 汇总统计
    returns = [r["total_return_pct"] for r in results]
    excess = [r["excess_return_pct"] for r in results]
    win_rates = [r["win_rate_pct"] for r in results]
    drawdowns = [r["max_drawdown_pct"] for r in results]
    bh_returns = [r["buy_hold_return_pct"] for r in results]

    profitable = [r for r in results if r["total_return_pct"] > 0]
    beat_bh = [r for r in results if r["excess_return_pct"] > 0]

    # 排名
    sorted_by_return = sorted(results, key=lambda x: x["total_return_pct"], reverse=True)

    summary = {
        "backtest_config": {
            "stock_count": len(selected),
            "success_count": success_count,
            "fail_count": fail_count,
            "days": days,
            "capital": capital,
        },
        "overall_metrics": {
            "avg_return_pct": round(sum(returns) / len(returns), 2),
            "median_return_pct": round(sorted(returns)[len(returns) // 2], 2),
            "max_return_pct": round(max(returns), 2),
            "min_return_pct": round(min(returns), 2),
            "std_return_pct": round((sum((r - sum(returns)/len(returns))**2 for r in returns) / len(returns)) ** 0.5, 2),
            "profitable_count": len(profitable),
            "profitable_pct": round(len(profitable) / len(results) * 100, 1),
            "avg_max_drawdown_pct": round(sum(drawdowns) / len(drawdowns), 2),
            "avg_win_rate_pct": round(sum(win_rates) / len(win_rates), 1),
        },
        "vs_buy_hold": {
            "avg_buy_hold_return_pct": round(sum(bh_returns) / len(bh_returns), 2),
            "avg_excess_return_pct": round(sum(excess) / len(excess), 2),
            "beat_buy_hold_count": len(beat_bh),
            "beat_buy_hold_pct": round(len(beat_bh) / len(results) * 100, 1),
        },
        "top10": sorted_by_return[:10],
        "bottom10": sorted_by_return[-10:],
    }

    return summary


def main():
    import io
    if os.name == "nt":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="批量多标的回测")
    parser.add_argument("--n", type=int, default=100, help="回测标的数量")
    parser.add_argument("--days", type=int, default=180, help="回测天数")
    parser.add_argument("--capital", type=float, default=100000, help="初始资金")
    parser.add_argument("--seed", type=int, default=42, help="随机种子(可复现)")
    args = parser.parse_args()

    result = batch_backtest(args.n, args.days, args.capital, args.seed)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
