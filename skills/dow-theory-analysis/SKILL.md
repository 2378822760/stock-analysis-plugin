---
name: dow-theory-analysis
description: |
  道氏理论分析。识别主要趋势、次要趋势，确认趋势延续或反转信号。
  支持: /dow-theory-analysis <股票代码> [--period <周期>] [--count <K线数>]
  触发关键词: 道氏理论, 趋势分析, 支撑阻力, 高点低点, dow theory, trend
include: scripts/dow_theory.py
---

# 道氏理论分析 (Dow Theory Analysis)

## Overview

道氏理论是技术分析的基石。通过识别高低点序列判断趋势方向，结合成交量验证趋势有效性。

## 六大原则

1. **市场包含一切信息** — 价格反映所有已知信息
2. **三种趋势** — 主要趋势(数月~数年) > 次要趋势(数周~数月) > 短期波动(数日)
3. **主要趋势三阶段** — 积累期 → 参与期 → 分配期
4. **趋势必须用量确认** — 量增配合价涨确认上升趋势
5. **趋势持续直到反转信号** — 不要轻易判断趋势结束
6. **指数必须相互验证** — (在本工具中用均线共振替代)

## 趋势判断规则

| 模式 | 判定 |
|------|------|
| 高点更高 + 低点更高 | 上升趋势 |
| 高点更低 + 低点更低 | 下降趋势 |
| 无规律高低点 | 横盘震荡 |
| 高点更高但低点更低 | 扩张形态(波动加大) |

## Usage

```
/dow-theory-analysis sh600519                     # 茅台道氏趋势分析
/dow-theory-analysis sz300750 --count 120         # 宁德120日趋势分析
```

## Execution Flow

### Step 1: 获取数据并分析

```bash
python D:\code\stock-analysis-plugin\skills\dow-theory-analysis\scripts\dow_theory.py --code sh600519 --period day --count 120
```

### Step 2: 输出解读

- `swing_highs/swing_lows`: 波段高低点序列
- `primary_trend`: 主要趋势方向及强度
- `secondary_trend`: 次要趋势(回调/反弹)
- `support_resistance`: 关键支撑阻力位
- `ma_alignment`: 均线排列状态
- `trend_phase`: 当前阶段(积累/参与/分配)
- `signals`: 趋势信号
