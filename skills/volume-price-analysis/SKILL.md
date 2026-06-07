---
name: volume-price-analysis
description: |
  量价分析。通过成交量与价格关系判断趋势强度、背离、突破有效性。
  支持: /volume-price-analysis <股票代码> [--period <周期>] [--count <K线数>]
  触发关键词: 量价分析, 放量, 缩量, 量价背离, 成交量, volume price, OBV
include: scripts/volume_price.py
---

# 量价分析 (Volume-Price Analysis)

## Overview

成交量是价格的先行指标。通过量价关系分析趋势健康度、识别背离信号和突破确认。

## 核心理论

| 量价关系 | 含义 | 信号 |
|----------|------|------|
| 价涨量增 | 趋势健康 | 持续看多 |
| 价涨量缩 | 上涨乏力 | 警惕见顶 |
| 价跌量增 | 恐慌抛售 | 加速下跌 |
| 价跌量缩 | 惜售明显 | 底部将近 |
| 放量突破 | 有效突破 | 跟随方向 |
| 缩量回调 | 洗盘特征 | 回调买入 |

## 分析指标

- **量比** (Volume Ratio): 当日量 / 5日均量
- **OBV** (On Balance Volume): 累积量能方向
- **量价背离**: 价格新高/新低但量能未配合
- **放量/缩量阈值**: 相对5日均量的倍数
- **量能趋势**: 5/10/20日均量走势

## Usage

```
/volume-price-analysis sh600519                    # 茅台量价分析
/volume-price-analysis sz300750 --period day --count 60
```

## Execution Flow

### Step 1: 获取数据并分析

```bash
python D:\code\stock-analysis-plugin\skills\volume-price-analysis\scripts\volume_price.py --code sh600519 --period day --count 60
```

### Step 2: 输出解读

- `volume_trend`: 量能趋势方向
- `price_volume_relation`: 当前量价关系
- `divergences`: 量价背离点
- `breakouts`: 放量突破事件
- `obv_trend`: OBV 累积趋势
- `signals`: 交易信号
