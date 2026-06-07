#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
个股数据获取工具 - Stock Data Fetcher
数据源: 新浪财经、腾讯行情、东方财富
"""

import argparse
import json
import re
import sys
import time
import urllib.request
from typing import Optional


SINA_REALTIME_URL = "http://hq.sinajs.cn/rn={ts}&list={codes}"
SINA_KLINE_URL = "http://quotes.sina.cn/cn/api/json_v2.php/CN_MarketDataService.getKLineData?symbol={code}&scale={scale}&ma=no&datalen={count}"
TENCENT_REALTIME_URL = "http://qt.gtimg.cn/q={codes}"
TENCENT_KLINE_URL = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},{ktype},,,{count},qfq"
EASTMONEY_INFO_URL = "https://push2.eastmoney.com/api/qt/stock/get?secid={secid}&fields=f43,f44,f45,f46,f47,f48,f50,f51,f52,f55,f57,f58,f60,f116,f117,f162,f167,f168,f169,f170,f171,f292"

KLINE_SCALE_MAP = {
    "5": "5", "15": "15", "30": "30", "60": "60",
    "day": "240", "week": "1680", "month": "7200",
}

HEADERS_SINA = {
    "Referer": "https://finance.sina.com.cn/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}

HEADERS_TENCENT = {
    "Referer": "https://gu.qq.com/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}


def http_get(url: str, headers: dict, encoding: str = "utf-8") -> str:
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.read().decode(encoding)
    except Exception as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        return ""


def fetch_realtime_sina(codes: list[str]) -> list[dict]:
    ts = int(time.time() * 1000)
    url = SINA_REALTIME_URL.format(ts=ts, codes=",".join(codes))
    raw = http_get(url, HEADERS_SINA, encoding="gb18030")
    if not raw:
        return []

    results = []
    for line in raw.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        match = re.match(r'var hq_str_(\w+)="(.*)";?', line)
        if not match:
            continue
        code = match.group(1)
        data_str = match.group(2)
        if not data_str:
            results.append({"code": code, "error": "no data (suspended or invalid)"})
            continue

        fields = data_str.split(",")
        result = parse_sina_fields(code, fields)
        if result:
            results.append(result)
    return results


def parse_sina_fields(code: str, fields: list[str]) -> Optional[dict]:
    try:
        if code.startswith("sh") or code.startswith("sz"):
            return parse_sina_a_share(code, fields)
        elif code.startswith("hk"):
            return parse_sina_hk(code, fields)
        elif code.startswith("gb_") or code.startswith("us"):
            return parse_sina_us(code, fields)
    except (IndexError, ValueError) as e:
        return {"code": code, "error": f"parse failed: {e}"}
    return {"code": code, "error": "unknown market"}


def parse_sina_a_share(code: str, f: list[str]) -> dict:
    return {
        "code": code,
        "name": f[0],
        "open": float(f[1]) if f[1] else 0,
        "pre_close": float(f[2]) if f[2] else 0,
        "price": float(f[3]) if f[3] else 0,
        "high": float(f[4]) if f[4] else 0,
        "low": float(f[5]) if f[5] else 0,
        "volume": int(float(f[8])) if f[8] else 0,
        "amount": float(f[9]) if f[9] else 0,
        "date": f[30] if len(f) > 30 else "",
        "time": f[31] if len(f) > 31 else "",
        "change": round(float(f[3]) - float(f[2]), 3) if f[3] and f[2] else 0,
        "change_pct": round((float(f[3]) - float(f[2])) / float(f[2]) * 100, 2) if f[3] and f[2] and float(f[2]) != 0 else 0,
        "bid1_price": float(f[11]) if len(f) > 11 and f[11] else 0,
        "bid1_vol": int(float(f[10])) if len(f) > 10 and f[10] else 0,
        "ask1_price": float(f[21]) if len(f) > 21 and f[21] else 0,
        "ask1_vol": int(float(f[20])) if len(f) > 20 and f[20] else 0,
    }


def parse_sina_hk(code: str, f: list[str]) -> dict:
    return {
        "code": code,
        "name": f[1] if len(f) > 1 else "",
        "open": float(f[2]) if len(f) > 2 and f[2] else 0,
        "pre_close": float(f[3]) if len(f) > 3 and f[3] else 0,
        "high": float(f[4]) if len(f) > 4 and f[4] else 0,
        "low": float(f[5]) if len(f) > 5 and f[5] else 0,
        "price": float(f[6]) if len(f) > 6 and f[6] else 0,
        "change": float(f[7]) if len(f) > 7 and f[7] else 0,
        "change_pct": float(f[8]) if len(f) > 8 and f[8] else 0,
        "volume": int(float(f[12])) if len(f) > 12 and f[12] else 0,
        "amount": float(f[11]) if len(f) > 11 and f[11] else 0,
        "date": f[17] if len(f) > 17 else "",
        "time": f[18] if len(f) > 18 else "",
    }


def parse_sina_us(code: str, f: list[str]) -> dict:
    return {
        "code": code,
        "name": f[0] if f[0] else "",
        "price": float(f[1]) if len(f) > 1 and f[1] else 0,
        "change_pct": float(f[2]) if len(f) > 2 and f[2] else 0,
        "time": f[3] if len(f) > 3 else "",
        "change": float(f[4]) if len(f) > 4 and f[4] else 0,
        "open": float(f[5]) if len(f) > 5 and f[5] else 0,
        "high": float(f[6]) if len(f) > 6 and f[6] else 0,
        "low": float(f[7]) if len(f) > 7 and f[7] else 0,
        "pre_close": float(f[26]) if len(f) > 26 and f[26] else 0,
        "volume": int(float(f[10])) if len(f) > 10 and f[10] else 0,
        "amount": 0,
        "date": "",
    }


def fetch_realtime_tencent(codes: list[str]) -> list[dict]:
    tx_codes = []
    for c in codes:
        if c.startswith("hk"):
            tx_codes.append("r_hk" + c[2:])
        elif c.startswith("sh") or c.startswith("sz"):
            tx_codes.append(c)
        else:
            tx_codes.append(c)

    url = TENCENT_REALTIME_URL.format(codes=",".join(tx_codes))
    raw = http_get(url, HEADERS_TENCENT, encoding="gb18030")
    if not raw:
        return []

    results = []
    for line in raw.strip().split("\n"):
        line = line.strip()
        match = re.match(r'v_(\w+)="(.*)";?', line)
        if not match:
            continue
        code = match.group(1)
        data_str = match.group(2)
        if not data_str:
            continue
        fields = data_str.split("~")
        if len(fields) < 45:
            continue
        try:
            results.append({
                "code": code,
                "name": fields[1],
                "price": float(fields[3]) if fields[3] else 0,
                "change": float(fields[31]) if fields[31] else 0,
                "change_pct": float(fields[32]) if fields[32] else 0,
                "open": float(fields[5]) if fields[5] else 0,
                "high": float(fields[33]) if fields[33] else 0,
                "low": float(fields[34]) if fields[34] else 0,
                "pre_close": float(fields[4]) if fields[4] else 0,
                "volume": int(float(fields[36])) if fields[36] else 0,
                "amount": float(fields[37]) if fields[37] else 0,
                "date": fields[30][:8] if len(fields[30]) >= 8 else "",
                "time": fields[30][8:] if len(fields[30]) > 8 else "",
                "turnover_rate": float(fields[38]) if len(fields) > 38 and fields[38] else 0,
                "pe_ratio": float(fields[39]) if len(fields) > 39 and fields[39] else 0,
                "market_cap": float(fields[45]) if len(fields) > 45 and fields[45] else 0,
            })
        except (ValueError, IndexError):
            continue
    return results


def fetch_kline(code: str, period: str = "day", count: int = 60) -> dict:
    scale = KLINE_SCALE_MAP.get(period)
    if not scale:
        return {"error": f"invalid period: {period}, use: {list(KLINE_SCALE_MAP.keys())}"}

    if code.startswith("hk") or code.startswith("us") or code.startswith("gb_"):
        return fetch_kline_tencent(code, period, count)

    url = SINA_KLINE_URL.format(code=code, scale=scale, count=count)
    raw = http_get(url, HEADERS_SINA)
    if not raw:
        return {"code": code, "period": period, "data": [], "error": "fetch failed"}

    try:
        items = json.loads(raw)
    except json.JSONDecodeError:
        return {"code": code, "period": period, "data": [], "error": "invalid json response"}

    data = []
    for item in items:
        data.append({
            "date": item.get("day", ""),
            "open": float(item.get("open", 0)),
            "high": float(item.get("high", 0)),
            "low": float(item.get("low", 0)),
            "close": float(item.get("close", 0)),
            "volume": int(float(item.get("volume", 0))),
        })

    return {"code": code, "period": period, "count": len(data), "data": data}


def fetch_kline_tencent(code: str, period: str = "day", count: int = 60) -> dict:
    ktype_map = {"day": "day", "week": "week", "month": "month", "60": "60min", "30": "30min", "15": "15min", "5": "5min"}
    ktype = ktype_map.get(period, "day")

    if code.startswith("hk"):
        tx_code = "hk" + code[2:]
    elif code.startswith("us") or code.startswith("gb_"):
        tx_code = "us" + code.replace("us_", ".").replace("us", ".")
    else:
        tx_code = code

    url = TENCENT_KLINE_URL.format(code=tx_code, ktype=ktype, count=count)
    raw = http_get(url, HEADERS_TENCENT)
    if not raw:
        return {"code": code, "period": period, "data": [], "error": "fetch failed"}

    try:
        resp = json.loads(raw)
        stock_data = resp.get("data", {}).get(tx_code, {})
        kline_key = f"qfq{ktype}" if ktype in ("day", "week", "month") else ktype
        if kline_key not in stock_data:
            kline_key = next((k for k in stock_data if "qfq" in k or ktype in k), None)
        items = stock_data.get(kline_key, []) if kline_key else []
    except (json.JSONDecodeError, AttributeError):
        return {"code": code, "period": period, "data": [], "error": "parse failed"}

    data = []
    for item in items:
        if isinstance(item, list) and len(item) >= 5:
            data.append({
                "date": item[0],
                "open": float(item[1]),
                "close": float(item[2]),
                "high": float(item[3]),
                "low": float(item[4]),
                "volume": int(float(item[5])) if len(item) > 5 else 0,
            })

    return {"code": code, "period": period, "count": len(data), "data": data}


def fetch_stock_info(code: str) -> dict:
    """使用腾讯行情接口获取个股详细信息（含市盈率、换手率、市值等）"""
    results = fetch_realtime_tencent([code])
    if not results:
        return {"code": code, "error": "fetch failed"}
    return results[0]


def main():
    import io, os
    if os.name == "nt":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="Stock Data Fetcher")
    parser.add_argument("--mode", choices=["realtime", "kline", "info"], default="realtime",
                        help="Fetch mode: realtime (default), kline, info")
    parser.add_argument("--codes", type=str, help="Comma-separated stock codes (for realtime)")
    parser.add_argument("--code", type=str, help="Single stock code (for kline/info)")
    parser.add_argument("--period", type=str, default="day",
                        help="K-line period: 5/15/30/60/day/week/month")
    parser.add_argument("--count", type=int, default=60, help="Number of K-line bars")
    parser.add_argument("--source", choices=["sina", "tencent"], default="sina",
                        help="Data source for realtime (default: sina)")

    args = parser.parse_args()

    if args.mode == "realtime":
        if not args.codes:
            print(json.dumps({"error": "please provide --codes, e.g. --codes sh600519,sz000858"}))
            sys.exit(1)
        codes = [c.strip() for c in args.codes.split(",") if c.strip()]
        if args.source == "tencent":
            result = fetch_realtime_tencent(codes)
        else:
            result = fetch_realtime_sina(codes)
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif args.mode == "kline":
        if not args.code:
            print(json.dumps({"error": "please provide --code, e.g. --code sh600519"}))
            sys.exit(1)
        result = fetch_kline(args.code, args.period, args.count)
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif args.mode == "info":
        if not args.code:
            print(json.dumps({"error": "please provide --code, e.g. --code sh600519"}))
            sys.exit(1)
        result = fetch_stock_info(args.code)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
