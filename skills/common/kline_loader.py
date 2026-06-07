# -*- coding: utf-8 -*-
"""K线数据加载器 - 从 fetch_stock.py 获取数据并转为统一格式"""

import json
import subprocess
import sys
import os

FETCH_SCRIPT = os.path.join(os.path.dirname(__file__), "..", "fetch-stock-data", "scripts", "fetch_stock.py")


def load_kline(code: str, period: str = "day", count: int = 120) -> list[dict]:
    """调用 fetch_stock.py 获取 K 线数据，返回 list of dict"""
    cmd = [sys.executable, FETCH_SCRIPT, "--mode", "kline", "--code", code, "--period", period, "--count", str(count)]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        return []
    try:
        data = json.loads(result.stdout)
        return data.get("data", [])
    except json.JSONDecodeError:
        return []


def load_realtime(codes: list[str]) -> list[dict]:
    """获取实时行情"""
    cmd = [sys.executable, FETCH_SCRIPT, "--mode", "realtime", "--codes", ",".join(codes)]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        return []
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return []
