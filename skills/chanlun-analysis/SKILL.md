---
name: chanlun-analysis
description: |
  缠中说禅(缠论)技术分析。识别笔、线段、中枢、背驰，给出买卖点信号。
  支持: /chanlun-analysis <股票代码> [--period <周期>] [--count <K线数>]
  触发关键词: 缠论分析, 缠中说禅, 笔段中枢, 买卖点, chanlun
include: scripts/chanlun.py
---

# 缠中说禅分析 (Chanlun Analysis)

## Overview

基于缠中说禅理论，对个股 K 线进行分型→笔→线段→中枢→买卖点的层层递进分析。

## 核心概念

| 概念 | 定义 |
|------|------|
| 顶分型 | 三根 K 线中间最高 |
| 底分型 | 三根 K 线中间最低 |
| 笔 | 顶分型到底分型（或反向）之间至少 5 根 K 线 |
| 线段 | 至少 3 笔构成，方向一致 |
| 中枢 | 至少 3 笔重叠区间 |
| 背驰 | MACD 面积缩小但价格创新高/低 |
| 一买 | 下跌趋势中第一个底背驰点 |
| 二买 | 一买后回踩不破中枢下沿 |
| 三买 | 中枢上移后回踩不破前中枢高点 |

## Usage

```
/chanlun-analysis sh600519                         # 茅台缠论分析(日线120根)
/chanlun-analysis sz300750 --period 30 --count 200 # 宁德30分钟线
```

## Execution Flow

### Step 1: 获取 K 线数据

```bash
python D:\code\stock-analysis-plugin\skills\chanlun-analysis\scripts\chanlun.py --code sh600519 --period day --count 120
```

### Step 2: 解读输出

脚本输出 JSON 包含：
- `fractals`: 分型列表（顶/底，位置，价格）
- `strokes`: 笔列表（起止点，方向）
- `segments`: 线段列表
- `hubs`: 中枢列表（上沿ZG，下沿ZD，区间）
- `divergences`: 背驰点
- `signals`: 当前买卖点信号

### Step 3: 综合研判

根据输出为用户分析：
1. 当前处于哪一级别的走势中
2. 中枢位置与当前价格的关系
3. 是否存在背驰信号
4. 最近的买卖点及其级别

## Example Output

```json
{
  "code": "sh600519",
  "period": "day",
  "fractals": [
    {"index": 5, "type": "top", "price": 1350.0, "date": "2026-05-10"},
    {"index": 12, "type": "bottom", "price": 1280.0, "date": "2026-05-20"}
  ],
  "strokes": [
    {"start": 0, "end": 5, "direction": "up", "high": 1350.0, "low": 1200.0},
    {"start": 5, "end": 12, "direction": "down", "high": 1350.0, "low": 1280.0}
  ],
  "hubs": [
    {"zg": 1320.0, "zd": 1280.0, "start": 5, "end": 20}
  ],
  "signals": {
    "current_position": "在中枢内震荡",
    "buy_signals": ["二买信号：回踩中枢下沿1280附近"],
    "sell_signals": [],
    "trend": "日线级别下跌笔进行中"
  }
}
```
