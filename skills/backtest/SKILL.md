---
name: backtest
description: |
  多因子综合交易策略回测引擎。融合缠论、蜡烛图、量价、道氏、技术指标五大体系信号进行回测。
  支持: /backtest <股票代码> [--days <天数>] [--capital <初始资金>] [--strategy <策略名>]
  触发关键词: 回测, backtest, 策略测试, 模拟交易, 收益率
include: scripts/backtest_engine.py
---

# 多因子策略回测 (Multi-Factor Backtest)

## Overview

融合五大分析体系的信号，构建多因子交易策略并进行历史回测，评估策略表现。

## 策略体系

### 信号来源与权重

| 来源 | 权重 | 买入信号 | 卖出信号 |
|------|------|----------|----------|
| 技术指标(MACD/KDJ/RSI/BOLL) | 30% | 金叉/超卖/下轨 | 死叉/超买/上轨 |
| 蜡烛图形态 | 20% | 看涨形态(吞没/启明星) | 看跌形态(吞没/黄昏星) |
| 量价关系 | 20% | 缩量止跌/放量突破 | 量价背离/放量下跌 |
| 道氏趋势 | 20% | 上升趋势+回调 | 下降趋势+反弹 |
| 缠论 | 10% | 底背驰/二买三买 | 顶背驰 |

### 交易规则

- **开仓条件**: 多因子综合得分 ≥ 60 (满分100)
- **平仓条件**: 综合得分 ≤ 30 或触发止损/止盈
- **止损**: ATR × 2 (约4-5%)
- **止盈**: ATR × 4 (约8-10%)
- **仓位管理**: 单笔最大仓位 100%（回测简化）

## Usage

```
/backtest sh600519 --days 60                    # 茅台60天回测
/backtest sz300750 --days 120 --capital 100000  # 宁德120天回测,10万本金
```

## Execution Flow

### Step 1: 执行回测

```bash
python D:\code\stock-analysis-plugin\skills\backtest\scripts\backtest_engine.py --code sh600519 --days 60 --capital 100000
```

### Step 2: 解读输出

- `trades`: 所有交易记录
- `metrics`: 收益率/最大回撤/胜率/盈亏比等
- `daily_equity`: 每日权益曲线
- `signals_log`: 每日信号明细
