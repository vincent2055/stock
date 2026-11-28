# A股复盘看盘工作台（stock）

A 股收盘后全维度复盘看盘工作台。产出自包含单文件 HTML（`trade-review.html`），覆盖指数、涨跌家数、涨停/跌停/炸板、国际指数、板块多周期龙头、龙头股/领跌股、自选股五维评分与持仓分级。

## 架构（重要）

- **页面是「云数据库驱动」**：`trade-review.html` 打开时通过 WorkBuddy 云服务 SDK 读取历史快照，支持「历史日期」下拉切换 + 「趋势」Tab（市场评分/涨跌家数/涨停跌停/成交额四张折线图）。
- **数据存云端**：三类表 `daily_snapshot`（每日快照）、`sector_daily`（板块）、`stock_daily`（个股），公开可读。
- **每天 15:30 定时任务**：拉数据 → 算指标 → 写入云数据库 → 重新发布（链接不变）。

## 应用标识（跨机协作必需，非敏感）

| 项 | 值 |
|---|---|
| 应用 ID（appId / applicationId） | `wbapp_3nDZ8SaXuRpaEnS9B3eHIs` |
| 云服务 endpoint | `https://stock-review-dashboard-22376.app.workbuddy.host` |
| publishableKey | `wbpk_3nDZ8SaXuRpaEnS9B3eHIs_F0HFMNGPG45ELc8ekFNnQ8GCfiFELLly` |

> `publishableKey` 本身无权限，服务器有 Origin 匹配校验，可公开。

## 数据源

1. 腾讯自选股 westock-mcp（主源）：指数、涨跌分布、板块、自选股、板块多周期
2. 东方财富 curl：国际指数、涨停/跌停/炸板池
3. 新浪 curl：北证50（bj899050，GBK）
4. 东方财富妙想选股器 mx-stocks-screener：周期龙头股、领跌股（精确）

## 目录结构

- `trade-review.html` —— 交付物（云数据库驱动，跨设备同源）
- `batch_query.py` —— 妙想选股器查周期龙头股 + 领跌股（核心，可复用）
- `compute.py` —— 个股五维评分/分级/止损计算（数据为硬编码示例，需改造）
- `seed_db.py` —— 历史数据回填云数据库
- `sector_data.json` —— 124 个申万二级板块名单（脚本依赖，需保留）
- 其余 `*.py` / `*.json` —— 历史采集/计算的中间产物（多数为一次性脚本）

## 换机协作（家里 ↔ 单位）

1. `git clone https://github.com/vincent2055/stock.git`（公有仓库，无需认证）
2. 同一 WorkBuddy 账号登录，激活云服务（reuse `wbapp_3nDZ8SaXuRpaEnS9B3eHIs`）
3. 妙想选股器需重新扫码授权（凭据不随 git 同步）
4. 定时任务需在目标机重建（automation 不随 git 同步）

## 约定

- 涨红跌绿（A股惯例）；行情为收盘一次性快照，复盘导向，页面不实时刷新。
- ⚠️ 本内容由 AI 基于公开数据整理生成，仅供参考，不构成任何投资建议。投资有风险，决策需谨慎。
