---
name: technical-indicators
description: |
  经典技术指标计算与信号分析。支持 MACD、KDJ、布林带、RSI、均线等。
  支持: /technical-indicators <股票代码> [--indicators <指标列表>] [--period <周期>] [--count <K线数>]
  触发关键词: MACD, KDJ, 布林带, RSI, 均线, 金叉, 死叉, 超买, 超卖, 技术指标, bollinger
include: scripts/indicators.py
---

# 技术指标分析 (Technical Indicators)

## Overview

计算经典技术指标并给出交易信号，支持多指标组合研判。

## 支持的指标

| 指标 | 参数 | 信号类型 |
|------|------|----------|
| **MACD** | fast=12, slow=26, signal=9 | 金叉/死叉, 零轴上下, 柱状缩放 |
| **KDJ** | n=9, m1=3, m2=3 | 超买(>80)/超卖(<20), 金叉/死叉 |
| **BOLL** | period=20, std=2 | 突破上轨/下轨, 收口/开口 |
| **RSI** | period=14 | 超买(>70)/超卖(<30), 背离 |
| **MA** | 5/10/20/60/120 | 多头/空头排列, 金叉/死叉 |
| **ATR** | period=14 | 波动率高低, 止损参考 |
| **CCI** | period=14 | 超买(>100)/超卖(<-100) |
| **WR** | period=14 | 超买(<-80)/超卖(>-20) |

## Usage

```
/technical-indicators sh600519                              # 全部指标
/technical-indicators sh600519 --indicators macd,kdj,boll   # 指定指标
/technical-indicators sz300750 --period 60 --count 100      # 60分钟线
```

## Execution Flow

### Step 1: 获取数据并计算

```bash
python D:\code\stock-analysis-plugin\skills\technical-indicators\scripts\indicators.py --code sh600519 --period day --count 120 --indicators all
```

### Step 2: 解读输出

输出包含每个指标的：
- `values`: 最近N个计算值
- `signal`: 当前信号（买/卖/中性）
- `description`: 信号描述

### Step 3: 多指标共振

统计各指标多空方向，共振越强信号越可靠：
- 3个以上指标同向 → 强信号
- 2个同向 → 中等信号
- 指标分歧 → 观望
