---
name: fetch-stock-data
description: |
  获取个股实时行情、K线历史数据。
  支持: /fetch-stock-data <股票代码> [--kline <周期>] [--count <天数>]
  触发关键词: 获取行情, 查看股价, K线数据, 实时数据, stock data, realtime quote
include: scripts/fetch_stock.py
---

# 获取个股数据 (Fetch Stock Data)

## Overview

从新浪财经、腾讯行情等数据源获取个股实时行情和 K 线历史数据，输出结构化 JSON 供后续分析使用。

## Usage

```
/fetch-stock-data sh600519                          # 贵州茅台实时行情
/fetch-stock-data sh600519,sz000858                 # 多只股票实时行情
/fetch-stock-data sh600519 --kline day --count 60   # 日K线 60天
/fetch-stock-data hk00700 --kline week --count 20   # 腾讯港股周K线
```

### 股票代码格式

| 市场 | 前缀 | 示例 |
|------|------|------|
| 上交所 | sh | sh600519 (贵州茅台) |
| 深交所 | sz | sz000858 (五粮液) |
| 港股 | hk | hk00700 (腾讯控股) |
| 美股 | us_ | us_AAPL (苹果) |

### K线周期

`5` / `15` / `30` / `60`（分钟线），`day`（日线），`week`（周线），`month`（月线）

## Execution Flow

### Step 1: 解析用户输入

从用户消息中提取：
- 股票代码（必需）
- 模式：`realtime`（默认）或 `kline`
- K线参数：周期 (period)、数量 (count，默认 60)

### Step 2: 调用数据获取脚本

使用 Bash 工具执行 Python 脚本：

```bash
# 实时行情
python D:\code\stock-analysis-plugin\skills\fetch-stock-data\scripts\fetch_stock.py --mode realtime --codes sh600519,sz000858

# K线数据
python D:\code\stock-analysis-plugin\skills\fetch-stock-data\scripts\fetch_stock.py --mode kline --code sh600519 --period day --count 60

# 个股基本面
python D:\code\stock-analysis-plugin\skills\fetch-stock-data\scripts\fetch_stock.py --mode info --code sh600519
```

### Step 3: 解读输出

脚本输出 JSON 格式数据。根据用户意图：

**实时行情** — 展示为表格：股票名称、当前价、涨跌幅、成交量、成交额
**K线数据** — 展示为趋势描述或表格：日期、开高低收、成交量、涨跌幅
**基本面** — 展示关键财务指标

### Step 4: 错误处理

| 错误场景 | 处理方式 |
|----------|----------|
| 网络超时 | 提示用户检查网络，重试一次 |
| 无效代码 | 返回空数据时提示代码格式 |
| API 限频 | 等待 1 秒后重试 |
| 非交易时间 | 正常返回最后收盘数据，提示非交易时段 |

## Output Format

### 实时行情 JSON

```json
{
  "code": "sh600519",
  "name": "贵州茅台",
  "price": 1272.86,
  "change": 4.86,
  "change_pct": 0.38,
  "open": 1278.0,
  "high": 1283.0,
  "low": 1267.74,
  "pre_close": 1268.0,
  "volume": 3130397,
  "amount": 3984001862.0,
  "date": "2026-06-05",
  "time": "15:00:02"
}
```

### K线数据 JSON

```json
{
  "code": "sh600519",
  "period": "day",
  "data": [
    {
      "date": "2026-06-05",
      "open": 1278.0,
      "high": 1283.0,
      "low": 1267.74,
      "close": 1272.86,
      "volume": 3130397,
      "amount": 3984001862.0
    }
  ]
}
```

## Example

用户输入：`帮我看看茅台和五粮液的最新行情`

执行：
```bash
python D:\code\stock-analysis-plugin\skills\fetch-stock-data\scripts\fetch_stock.py --mode realtime --codes sh600519,sz000858
```

输出解读：
> **贵州茅台 (sh600519)**：当前价 1272.86，涨 0.38%，成交额 39.8 亿
> **五粮液 (sz000858)**：当前价 81.08，跌 0.02%，成交额 17.9 亿
