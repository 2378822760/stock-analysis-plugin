# Stock Analysis Plugin

个股分析 Claude Code 插件，提供 A 股 / 港股 / 美股实时行情与 K 线数据获取能力。

## Skills

| Skill | 用途 |
|-------|------|
| `fetch-stock-data` | 获取个股实时行情、K 线历史数据 |

## 数据源

- 新浪财经 (hq.sinajs.cn) — A 股实时行情 + K 线
- 腾讯行情 (qt.gtimg.cn) — 港股实时行情
- 东方财富 (eastmoney.com) — 基本面数据

## 使用方式

```bash
# 实时行情
python skills/fetch-stock-data/scripts/fetch_stock.py --mode realtime --codes sh600519,sz000858

# K 线数据 (日线，60 天)
python skills/fetch-stock-data/scripts/fetch_stock.py --mode kline --code sh600519 --period day --count 60

# 基本面信息
python skills/fetch-stock-data/scripts/fetch_stock.py --mode info --code sh600519
```

## 依赖

- Python 3.10+
- 无第三方依赖（仅使用标准库）
