---
name: candlestick-analysis
description: |
  日本蜡烛图技术分析。识别经典K线形态并给出交易信号。
  支持: /candlestick-analysis <股票代码> [--period <周期>] [--count <K线数>]
  触发关键词: 蜡烛图, K线形态, candlestick, 十字星, 锤子线, 吞没, 星线
include: scripts/candlestick.py
---

# 日本蜡烛图技术分析 (Candlestick Pattern Analysis)

## Overview

基于 Steve Nison《日本蜡烛图技术》，识别单根、双根、三根K线组合形态，判断反转与持续信号。

## 支持的形态

### 反转形态

| 类别 | 看涨 | 看跌 |
|------|------|------|
| 单根 | 锤子线, 倒锤子 | 上吊线, 射击之星 |
| 双根 | 看涨吞没, 刺透形态, 看涨孕线 | 看跌吞没, 乌云盖顶, 看跌孕线 |
| 三根 | 启明星, 红三兵 | 黄昏星, 三只乌鸦 |
| 特殊 | 十字星(底部) | 十字星(顶部), 墓碑十字 |

### 持续形态

| 形态 | 含义 |
|------|------|
| 上升三法 | 上涨中继 |
| 下降三法 | 下跌中继 |
| 并列阳线 | 趋势延续 |

## Usage

```
/candlestick-analysis sh600519                    # 茅台日线形态分析
/candlestick-analysis sz300750 --period 60        # 宁德60分钟K线形态
/candlestick-analysis sh601318 --count 30         # 平安最近30根K线
```

## Execution Flow

### Step 1: 获取数据并分析

```bash
python D:\code\stock-analysis-plugin\skills\candlestick-analysis\scripts\candlestick.py --code sh600519 --period day --count 60
```

### Step 2: 解读输出

输出包含：
- `patterns`: 识别到的所有形态（位置、类型、方向、可靠度）
- `recent_signals`: 最近5根K线内的活跃信号
- `summary`: 综合研判

### Step 3: 向用户解释

结合形态出现的位置（趋势顶/底/中段）判断有效性：
- 顶部出现看跌形态 → 高可靠
- 底部出现看涨形态 → 高可靠
- 无明确趋势中的形态 → 需结合其他指标确认
