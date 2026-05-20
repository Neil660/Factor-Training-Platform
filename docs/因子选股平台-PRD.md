# 因子选股平台 StockSelection - 产品需求文档 (PRD)

> 版本：v4.0
> 日期：2025-05-15
> 作者：黄成毅
> 状态：全面重构版（Python全栈 + 业界标准因子研究方法论）
> 参考：WorldQuant Alpha101 / Qlib / Alphalens / AkShare / Backtrader

---

## 一、项目概述

### 1.1 项目背景

量化投资的核心在于**发现、验证、优选有效因子**。本项目旨在构建一个面向个人投资者的**因子研究平台**，支持：

1. **全A股本地数据库**：一次性导入近5年所有A股日线数据，每日收盘后自动增量更新
2. **公式化因子引擎**：支持类似 WorldQuant Alpha101 的公式化因子定义，用户可用表达式语言自由组合因子
3. **业界标准因子验证**：IC/IR分析、分层回测（分5组看单调性）、样本内外测试，科学评估因子有效性
4. **模拟交易回测**：基于验证通过的因子，模拟真实交易（含A股交易规则、交易成本），检验实际收益

### 1.2 核心理念

```
传统PRD的思路：选股票 → 看行情 → 配因子 → 跑回测
本PRD的思路：  建数据 → 定因子 → 验因子 → 用因子

核心目标不是"看某只股票赚不赚钱"，
而是"找到在全市场范围内、跨时间段稳定有效的选股因子"。
```

### 1.3 已确认决策

| 决策项 | 结论 |
|--------|------|
| 市场范围 | 仅 A 股（沪深两市全部股票） |
| 技术栈 | **Python 全栈**（后端 FastAPI + 前端 React） |
| 数据源 | **AkShare**（免费、无需注册、数据全面）+ 备选 BaoStock |
| 数据存储 | 本地 SQLite（全量A股日线数据） |
| 因子引擎 | 公式化因子（类 Alpha101 表达式语言） |
| 验证方法 | IC/IR + 分层回测 + 样本内外测试 |
| 部署方式 | 本地开发 |
| 用户系统 | 单用户，无需登录 |
| UI 风格 | 暗色主题（金融风格） |

### 1.4 核心价值

- **数据自治**：全A股数据本地化，不依赖在线查询，研究速度快
- **因子驱动**：以因子为中心，而非以个股为中心
- **科学验证**：IC分析、分层回测、样本外测试，杜绝过拟合
- **公式自由**：支持 Alpha101 级别的公式化因子，不限于简单条件组合
- **零成本**：数据源完全免费，无需注册任何账号

---

## 二、系统架构

### 2.1 技术栈选型

| 层级 | 技术 | 理由 |
|------|------|------|
| **后端框架** | FastAPI (Python 3.11+) | 异步高性能、自动API文档、类型安全 |
| **数据获取** | AkShare | 免费无注册、覆盖全A股、接口稳定 |
| **数据存储** | SQLite + SQLAlchemy | 零配置、单文件、适合本地单用户 |
| **数据处理** | pandas + numpy | 量化计算标配 |
| **因子计算** | 自研公式引擎（基于 pandas eval / AST） | 支持 Alpha101 级别公式 |
| **因子分析** | alphalens-reloaded | 业界标准因子分析库（IC/分层/换手率） |
| **回测引擎** | 自研（基于 pandas 向量化计算） | 轻量、可控、贴合A股规则 |
| **前端框架** | React 18 + TypeScript + Vite | 生态成熟、组件化 |
| **UI 组件** | Ant Design 5 (暗色主题) | 中后台组件丰富 |
| **图表库** | ECharts 5 | K线图、分层收益图、IC时序图 |
| **前后端通信** | REST API (JSON) | 简单直接 |
| **任务队列** | Python asyncio + 后台线程 | 长时间因子计算不阻塞 |

### 2.2 项目结构

```
StockSelection/
├── docs/
│   └── PRD.md                          # 需求文档
├── backend/                            # Python 后端
│   ├── app/
│   │   ├── main.py                     # FastAPI 入口
│   │   ├── config.py                   # 配置（数据库路径、数据源等）
│   │   ├── models/                     # SQLAlchemy 模型
│   │   │   ├── stock.py                # 股票基础信息
│   │   │   ├── kline.py                # K线日线数据
│   │   │   ├── factor.py               # 因子配置
│   │   │   ├── backtest.py             # 回测记录
│   │   │   └── factor_analysis.py      # 因子分析结果
│   │   ├── services/
│   │   │   ├── data_sync.py            # 数据同步服务（初始化+每日更新）
│   │   │   ├── factor_engine.py        # 公式化因子引擎（核心）
│   │   │   ├── factor_analysis.py      # 因子有效性分析（IC/IR/分层）
│   │   │   ├── backtest_engine.py      # 模拟交易回测引擎
│   │   │   └── stock_service.py        # 股票查询服务
│   │   ├── routers/
│   │   │   ├── data.py                 # 数据管理 API
│   │   │   ├── stock.py                # 股票查询 API
│   │   │   ├── factor.py               # 因子管理 API
│   │   │   ├── analysis.py             # 因子分析 API
│   │   │   └── backtest.py             # 回测 API
│   │   ├── schemas/                    # Pydantic 请求/响应模型
│   │   └── utils/
│   │       ├── formula_parser.py       # 公式解析器（AST）
│   │       ├── operators.py            # 因子算子库（rank, delay, ts_mean...）
│   │       └── a_stock_rules.py        # A股交易规则（涨跌停、停牌等）
│   ├── data/
│   │   └── stock_data.db               # SQLite 数据库文件
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/                           # React 前端
│   ├── src/
│   │   ├── components/
│   │   │   ├── StockSearch/            # 股票搜索
│   │   │   ├── KLineChart/             # K线图
│   │   │   ├── FactorEditor/           # 因子公式编辑器（核心）
│   │   │   ├── ICChart/                # IC时序图
│   │   │   ├── QuantileChart/          # 分层收益图
│   │   │   ├── EquityCurve/            # 收益曲线
│   │   │   └── Layout/                 # 整体布局
│   │   ├── pages/
│   │   │   ├── DataManage/             # 数据管理（同步状态、更新）
│   │   │   ├── FactorLab/              # 因子实验室（定义+验证）
│   │   │   ├── FactorCompare/          # 因子对比
│   │   │   ├── Backtest/               # 模拟交易回测
│   │   │   └── StockExplore/           # 股票浏览（辅助）
│   │   ├── stores/                     # Zustand 状态管理
│   │   ├── services/                   # API 请求封装
│   │   └── types/                      # TypeScript 类型
│   ├── index.html
│   ├── vite.config.ts
│   └── package.json
├── scripts/
│   ├── init_data.py                    # 数据初始化脚本（一次性导入5年数据）
│   └── daily_update.py                 # 每日增量更新脚本
├── .gitignore
└── README.md
```

---

## 三、功能需求

### 模块一：数据管理（Data Layer）

#### F1.1 数据初始化 — 一次性导入近5年全A股数据

| 项目 | 说明 |
|------|------|
| 功能描述 | 首次运行时，批量下载近5年所有A股股票的日线数据到本地 SQLite |
| 数据范围 | 沪深两市全部A股（约5000+只），近5年日线 |
| 数据字段 | 日期、开盘价、收盘价、最高价、最低价、成交量、成交额、换手率、振幅、涨跌幅 |
| 数据源 | AkShare `stock_zh_a_hist()` 接口 |
| 执行方式 | 命令行脚本 `python scripts/init_data.py`，支持断点续传 |
| 耗时预估 | 约 2-4 小时（5000只 × 5年，含请求限速） |
| 优先级 | P0 |

**初始化流程：**

```
1. 调用 ak.stock_info_a_code_name() 获取全部A股代码+名称列表
2. 写入 stocks 表（代码、名称、市场）
3. 遍历每只股票：
   a. 调用 ak.stock_zh_a_hist(symbol, period='daily',
          start_date='20200101', end_date='今天', adjust='qfq')
   b. 数据校验：价格>0、最高>=最低、成交量>=0
   c. 写入 kline_daily 表
   d. 控制请求频率：每次请求间隔 0.5-1 秒
   e. 每100只股票打印一次进度
4. 记录同步状态到 sync_status 表
```

**断点续传机制：**
- 每只股票下载完成后记录进度
- 如果中断，重启后跳过已完成的股票
- 提供 `--force` 参数强制重新下载

#### F1.2 每日增量更新

| 项目 | 说明 |
|------|------|
| 功能描述 | 每个交易日收盘后，自动更新当日数据 |
| 触发方式 | 方式一：命令行 `python scripts/daily_update.py`；方式二：Web界面手动触发；方式三：系统定时任务（Windows 任务计划程序 / cron） |
| 更新逻辑 | 查询每只股票在 kline_daily 中的最新日期，从该日期+1天开始拉取增量数据 |
| 优先级 | P0 |

**增量更新流程：**

```
1. 查询 kline_daily 表中每只股票的 MAX(date) → last_date
2. 如果 last_date < 今天：
   a. 调用 ak.stock_zh_a_hist(symbol, start_date=last_date+1, end_date=今天)
   b. 追加写入 kline_daily 表
3. 更新 sync_status 表中的最后同步时间
4. 更新股票列表（检查新上市/退市股票）
```

#### F1.3 数据管理界面

| 项目 | 说明 |
|------|------|
| 功能描述 | Web 界面展示数据状态、手动触发更新 |
| 展示内容 | 股票总数、数据日期范围、最后更新时间、数据库大小 |
| 操作 | 手动触发增量更新、查看更新日志 |
| 优先级 | P1 |

```
┌──────────────────────────────────────────────────────────┐
│  数据管理                                                  │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  数据概览                                                 │
│  ┌─────────────────────────────────────────────────────┐ │
│  │  股票总数: 5,126    数据日期: 2020-01-02 ~ 2025-05-15 │ │
│  │  数据库大小: 2.3 GB  最后更新: 2025-05-15 15:30:00   │ │
│  │                                                     │ │
│  │  [增量更新]  [查看日志]                               │ │
│  └─────────────────────────────────────────────────────┘ │
│                                                          │
│  更新日志                                                 │
│  ┌─────────────────────────────────────────────────────┐ │
│  │  2025-05-15 15:30  增量更新完成，更新 5,126 只股票    │ │
│  │  2025-05-14 15:35  增量更新完成，更新 5,124 只股票    │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

---

### 模块二：公式化因子引擎（Factor Engine）— 核心

#### F2.1 因子表达式语言

用户通过**公式表达式**定义因子，而非简单的条件组合。设计一套类似 WorldQuant Alpha101 的表达式语言。

**支持的算子（Operators）：**

| 类别 | 算子 | 说明 | 示例 |
|------|------|------|------|
| **基础数据** | `open, high, low, close, volume, amount, turnover, pct_change` | 当日行情字段 | `close` |
| **横截面算子** | `rank(x)` | 截面排名（0~1归一化） | `rank(close)` |
| | `zscore(x)` | 截面标准化 | `zscore(volume)` |
| | `quantile(x, n)` | 截面分位数分组 | `quantile(pe, 5)` |
| **时序算子** | `delay(x, d)` | 取 d 天前的值 | `delay(close, 1)` = 昨收 |
| | `delta(x, d)` | x - delay(x, d) | `delta(close, 5)` = 5日价格变化 |
| | `ts_mean(x, d)` | d 日移动平均 | `ts_mean(close, 20)` = MA20 |
| | `ts_std(x, d)` | d 日标准差 | `ts_std(close, 20)` |
| | `ts_min(x, d)` | d 日最低值 | `ts_min(low, 20)` |
| | `ts_max(x, d)` | d 日最高值 | `ts_max(high, 20)` |
| | `ts_rank(x, d)` | d 日内排名 | `ts_rank(close, 20)` |
| | `ts_sum(x, d)` | d 日求和 | `ts_sum(volume, 5)` |
| | `ts_corr(x, y, d)` | d 日相关系数 | `ts_corr(close, volume, 10)` |
| | `ts_cov(x, y, d)` | d 日协方差 | `ts_cov(close, volume, 10)` |
| | `decay_linear(x, d)` | d 日线性衰减加权 | `decay_linear(close, 10)` |
| **数学运算** | `abs, log, sign, max, min, pow` | 标准数学函数 | `log(volume)` |
| | `+, -, *, /` | 四则运算 | `close / delay(close, 1) - 1` |
| | `>, <, ==, !=, &, \|` | 比较和逻辑运算 | `(close > open) * 1` |
| **条件算子** | `if_else(cond, x, y)` | 条件选择 | `if_else(close > open, volume, -volume)` |

**预设因子模板（Alpha101 经典子集）：**

```python
# Alpha#1: 动量反转因子
"rank(ts_rank(sign(delta(log(volume), 1)), 5))"

# Alpha#6: 量价相关性因子
"-1 * ts_corr(open, volume, 10)"

# Alpha#12: 价格动量因子
"sign(delta(volume, 1)) * (-1 * delta(close, 1))"

# Alpha#21: 均值回归因子
"if_else(ts_mean(close, 8) + ts_std(close, 8) < ts_mean(close, 2),
         -1, if_else(ts_mean(close, 2) < ts_mean(close, 8) - ts_std(close, 8),
                     1, -1 * delta(volume, 3)))"

# Alpha#41: 高低价动量
"pow(high * low, 0.5) - ts_mean(close, 10)"

# Alpha#53: 价格位置因子
"(close - ts_min(low, 12)) / (ts_max(high, 12) - ts_min(low, 12) + 1e-8)"

# 自定义: 低PE高ROE策略（条件型）
"rank(1/pe) * 0.5 + rank(roe) * 0.5"

# 自定义: 放量突破MA20
"if_else(close > ts_mean(close, 20), volume / ts_mean(volume, 20), 0)"
```

**基本面字段扩展（通过 AkShare 财务接口获取）：**

| 字段 | 说明 | 更新频率 |
|------|------|---------|
| `pe` | 市盈率(TTM) | 每日 |
| `pb` | 市净率 | 每日 |
| `ps` | 市销率 | 每日 |
| `roe` | 净资产收益率 | 季报 |
| `roa` | 总资产收益率 | 季报 |
| `revenue_growth` | 营收同比增长率 | 季报 |
| `profit_growth` | 净利润同比增长率 | 季报 |
| `dividend_yield` | 股息率 | 年报 |
| `market_cap` | 总市值(亿) | 每日 |
| `float_cap` | 流通市值(亿) | 每日 |

#### F2.2 因子编辑器界面

| 项目 | 说明 |
|------|------|
| 功能描述 | 提供代码编辑器风格的因子公式编辑界面，支持语法高亮、自动补全、实时校验 |
| 优先级 | P0 |

```
┌──────────────────────────────────────────────────────────────┐
│  因子实验室                                                    │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  因子名称: [低PE动量复合因子___________]                        │
│  因子描述: [结合估值和价格动量的复合因子__]                      │
│                                                              │
│  ┌─ 因子公式 ─────────────────────────────────────────────┐  │
│  │                                                         │  │
│  │  rank(1/pe) * 0.6 + rank(delta(close, 20)/             │  │
│  │  delay(close, 20)) * 0.4                               │  │
│  │                                                         │  │
│  │  ✓ 公式语法正确                                         │  │
│  └─────────────────────────────────────────────────────────┘  │
│                                                              │
│  预设模板: [Alpha#1] [Alpha#6] [Alpha#53] [低PE高ROE] [+更多]  │
│                                                              │
│  验证参数:                                                    │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ 验证区间:  [2020-01-01] ~ [2024-12-31]                  │ │
│  │ 调仓周期:  [每月] ▼    股票池: [全A股] ▼                  │ │
│  │ 分组数量:  [5] ▼       基准: [沪深300] ▼                  │ │
│  │                                                         │ │
│  │ 样本外设置:                                              │ │
│  │ 样本内: [2020-01-01] ~ [2023-12-31]  (训练)              │ │
│  │ 样本外: [2024-01-01] ~ [2024-12-31]  (验证)              │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                              │
│  [保存因子]  [开始验证]                                        │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

#### F2.3 因子管理

| 项目 | 说明 |
|------|------|
| 功能描述 | 创建、编辑、删除、克隆因子；查看因子列表和验证状态 |
| 因子属性 | 名称、描述、公式表达式、验证参数、验证结果（IC/IR等） |
| 优先级 | P0 |

**因子配置 JSON 结构：**

```json
{
  "name": "低PE动量复合因子",
  "description": "结合估值和价格动量的复合因子",
  "formula": "rank(1/pe) * 0.6 + rank(delta(close, 20) / delay(close, 20)) * 0.4",
  "params": {
    "stock_pool": "all_a",
    "rebalance_freq": "monthly",
    "n_quantiles": 5,
    "benchmark": "000300"
  },
  "validation": {
    "in_sample_start": "2020-01-01",
    "in_sample_end": "2023-12-31",
    "out_sample_start": "2024-01-01",
    "out_sample_end": "2024-12-31"
  }
}
```

---

### 模块三：因子验证系统（Factor Validation）— 核心

#### F3.1 IC/IR 分析

| 项目 | 说明 |
|------|------|
| 功能描述 | 计算因子在每个调仓周期的 IC 值，评估因子预测能力和稳定性 |
| 优先级 | P0 |

**计算逻辑：**

```
每个调仓日（如每月末）：
  1. 计算全市场每只股票的因子值 factor_i
  2. 计算每只股票在下一期（下个月）的收益率 return_i
  3. IC = spearman_corr(factor_values, future_returns)
  4. 记录该期的 IC 值

汇总：
  IC_mean = mean(所有期的IC)          → |IC_mean| > 0.03 为有效
  IC_std  = std(所有期的IC)
  IR      = IC_mean / IC_std          → IR > 0.5 为优秀
  IC_positive_rate = IC>0的比例        → > 50% 表示方向稳定
```

**IC 时序图展示：**

```
┌─────────────────────────────────────────────────┐
│  IC 时序分析                                      │
│                                                  │
│  IC均值: 0.052    IR: 0.68    IC>0占比: 62%      │
│  ✅ 因子有效且稳定                                │
│                                                  │
│  IC值                                            │
│  ↑  0.1 ┤   *                                    │
│         │  * *  *    *                            │
│  0.0 ───┤──────*──*──── IC均值线(0.052)           │
│         │        *  *  *                          │
│  -0.1 ┤              *                            │
│         └──────────────────────→ 时间             │
│         2020    2021    2022    2023    2024      │
│                                                  │
│  [样本内 ████████████████] [样本外 ██████]        │
└─────────────────────────────────────────────────┘
```

#### F3.2 分层回测（Quantile Analysis）

| 项目 | 说明 |
|------|------|
| 功能描述 | 按因子值将全市场股票分为N组（默认5组），分别计算各组收益，验证因子单调性 |
| 优先级 | P0 |

**计算逻辑：**

```
每个调仓日：
  1. 计算全市场所有股票的因子值
  2. 排除停牌、ST、上市不足60天的股票
  3. 按因子值从小到大排序，等分为5组（Q1~Q5）
  4. 每组内等权持有，持有到下一个调仓日
  5. 计算每组的持有期收益率

结果展示：
  - 各组累计收益曲线（Q1~Q5 + 基准）
  - 各组年化收益率柱状图
  - 多空收益 = Q5收益 - Q1收益（或反向）
  - 单调性检验：收益是否随分组递增/递减
```

**分层收益图展示：**

```
┌─────────────────────────────────────────────────┐
│  分层回测                                         │
│                                                  │
│  年化收益率(%)         累计收益曲线               │
│  ↑                    ↑                          │
│  │  ██                │      ╭── Q5(高因子)       │
│  │  ██  ██            │    ╭─╯                    │
│  │  ██  ██  ██        │  ──╯── Q4                 │
│  │  ██  ██  ██  ██    │─╯                         │
│  │  ██  ██  ██  ██ ██ ├──── 基准(沪深300)         │
│  └──────────────→     │  ╲── Q1(低因子)           │
│    Q1  Q2  Q3  Q4  Q5 └──────────────→ 时间      │
│                                                  │
│  ✅ 单调性良好：收益随因子值递增                    │
│  多空年化收益: +18.3%                             │
└─────────────────────────────────────────────────┘
```

#### F3.3 样本内外对比

| 项目 | 说明 |
|------|------|
| 功能描述 | 将验证区间分为样本内（训练期）和样本外（验证期），对比因子是否过拟合 |
| 优先级 | P0 |

**展示内容：**

| 指标 | 样本内 (2020-2023) | 样本外 (2024) | 判断 |
|------|-------------------|--------------|------|
| IC均值 | 0.058 | 0.045 | ✅ 衰减可接受 |
| IR | 0.72 | 0.61 | ✅ 依然>0.5 |
| 多空年化 | 22.5% | 15.3% | ✅ 依然显著 |
| Q5-Q1单调 | 是 | 是 | ✅ 结构稳定 |

**过拟合判断规则：**
- 样本外IC均值 < 样本内的50% → ⚠️ 警告过拟合
- 样本外IR < 0.3 → ⚠️ 因子不稳定
- 样本外失去单调性 → ❌ 因子失效

#### F3.4 因子验证结果汇总

每次验证完成后，生成一份**因子报告卡**：

```
┌──────────────────────────────────────────────────────────┐
│  因子报告卡: 低PE动量复合因子                               │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  综合评级: ⭐⭐⭐⭐ (优秀)                                │
│                                                          │
│  ┌─ 核心指标 ────────────────────────────────────────┐   │
│  │                                                    │   │
│  │  指标          样本内      样本外      评价         │   │
│  │  ─────────────────────────────────────────────     │   │
│  │  IC均值        0.058       0.045       ✅ 有效     │   │
│  │  IR            0.72        0.61        ✅ 优秀     │   │
│  │  IC>0占比      65%         60%         ✅ 稳定     │   │
│  │  多空年化      22.5%       15.3%       ✅ 显著     │   │
│  │  最大回撤      -12.3%      -8.7%       ✅ 可控     │   │
│  │  因子换手率    32%         35%         ✅ 适中     │   │
│  │  单调性        ✅ 是       ✅ 是       ✅ 稳定     │   │
│  │                                                    │   │
│  └────────────────────────────────────────────────────┘   │
│                                                          │
│  [查看详细图表]  [进入模拟回测]  [导出报告]                  │
└──────────────────────────────────────────────────────────┘
```

---

### 模块四：模拟交易回测（Backtest Simulation）

因子验证通过后，可以进一步用**模拟交易**检验实际收益（含交易成本、A股特殊规则）。

#### F4.1 回测配置

```json
{
  "factor_id": 1,
  "stock_pool": "all_a",
  "start_date": "2020-01-01",
  "end_date": "2024-12-31",
  "initial_capital": 100000,
  "rebalance_freq": "monthly",
  "select_method": "top_n",
  "top_n": 10,
  "trade_rules": {
    "commission_rate": 0.0003,
    "slippage": 0.001,
    "stamp_tax_rate": 0.0005,
    "position_sizing": "equal_weight",
    "max_positions": 10
  }
}
```

**回测逻辑：**

```
每个调仓日：
  1. 计算全市场因子值
  2. 按因子值排序，选取 Top N 只股票
  3. 排除停牌、一字涨停无法买入的股票
  4. 卖出不在新名单中的持仓（跌停顺延）
  5. 等权买入新标的（按手数取整）
  6. 扣除交易成本（佣金 + 滑点 + 印花税）
  7. 记录持仓快照和交易明细
```

**A股特色处理：**

| 场景 | 处理方式 |
|------|---------|
| 涨跌停判断 | 主板10%、创业板/科创板20%、北交所30% |
| 一字涨停 | 无法买入，顺延或换下一个标的 |
| 跌停卖出 | 无法卖出，顺延至下一个非跌停日 |
| 停牌处理 | 当日成交量=0 视为停牌，跳过 |
| ST股 | 默认排除，可配置是否包含 |
| 新股 | 上市不足60天不纳入 |

#### F4.2 回测结果展示

**a) 关键指标统计**

| 指标 | 计算公式 | 说明 |
|------|---------|------|
| 总收益率 | (最终资产 - 初始本金) / 初始本金 | — |
| 年化收益率 | (1 + 总收益率)^(365/天数) - 1 | — |
| 最大回撤 | max(峰值 - 谷值) / 峰值 | — |
| 夏普比率 | (年化收益 - 2.5%) / 年化波动率 | 无风险利率取2.5% |
| Calmar比率 | 年化收益率 / 最大回撤 | — |
| Sortino比率 | (年化收益 - 2.5%) / 下行波动率 | — |
| 胜率 | 盈利交易数 / 总交易数 | — |
| 盈亏比 | 平均盈利 / 平均亏损 | — |
| 换手率 | 调仓时变动的持仓比例 | — |
| 交易次数 | 总买卖次数 | — |
| 总交易成本 | 佣金 + 滑点 + 印花税 | — |

**b) 收益曲线 + 交易明细**（与原PRD v3.0相同，此处不再赘述）

---

### 模块五：因子对比（Factor Compare）

| 项目 | 说明 |
|------|------|
| 功能描述 | 同时选择多个已验证的因子，横向对比核心指标 |
| 对比维度 | IC/IR、分层收益、模拟回测收益、风险指标 |
| 优先级 | P1 |

```
┌─────────────────────────────────────────────────────────┐
│  因子对比                                                 │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  选择因子: [✓ 低PE动量] [✓ 量价相关性] [✓ 均值回归] [+]   │
│                                                          │
│  ┌─ 核心指标对比 ──────────────────────────────────────┐ │
│  │  指标        低PE动量   量价相关性  均值回归  基准    │ │
│  │  ─────────────────────────────────────────────     │ │
│  │  IC均值      0.052      0.038       0.041    -     │ │
│  │  IR          0.68       0.52        0.55     -     │ │
│  │  多空年化    18.3%      12.1%       14.5%    -     │ │
│  │  回测年化    25.6%      18.2%       20.1%    8.5%  │ │
│  │  最大回撤    -15.3%     -22.1%      -18.7%   -25%  │ │
│  │  夏普比率    1.82       1.15        1.35     0.45  │ │
│  └────────────────────────────────────────────────────┘ │
│                                                          │
│  [分层收益对比图]  [IC时序对比图]  [收益曲线叠加图]          │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

### 模块六：股票浏览（辅助模块）

保留原PRD的股票搜索和行情查看功能，作为辅助参考。此模块为 P2 优先级。

- F6.1 股票搜索（从本地数据库搜索）
- F6.2 K线图查看（从本地数据库读取）
- F6.3 个股因子值查看（查看某只股票在各因子上的得分）

---

## 四、数据库设计

```sql
-- 股票基础信息表
CREATE TABLE stocks (
    code        TEXT PRIMARY KEY,       -- 股票代码 如 "600519"
    name        TEXT NOT NULL,          -- 股票名称
    market      TEXT NOT NULL,          -- 市场 "SH" / "SZ"
    industry    TEXT,                   -- 所属行业
    list_date   TEXT,                   -- 上市日期
    is_st       INTEGER DEFAULT 0,      -- 是否ST
    updated_at  TEXT DEFAULT (datetime('now','localtime'))
);

-- 日线行情数据表（核心大表）
CREATE TABLE kline_daily (
    stock_code  TEXT NOT NULL,
    date        TEXT NOT NULL,
    open        REAL NOT NULL,
    close       REAL NOT NULL,
    high        REAL NOT NULL,
    low         REAL NOT NULL,
    volume      REAL NOT NULL,          -- 成交量(手)
    amount      REAL NOT NULL,          -- 成交额(元)
    turnover    REAL,                   -- 换手率(%)
    pct_change  REAL,                   -- 涨跌幅(%)
    amplitude   REAL,                   -- 振幅(%)
    PRIMARY KEY (stock_code, date)
);

-- 基本面数据表（每日更新的估值指标）
CREATE TABLE fundamental_daily (
    stock_code  TEXT NOT NULL,
    date        TEXT NOT NULL,
    pe_ttm      REAL,                   -- 市盈率(TTM)
    pb          REAL,                   -- 市净率
    ps_ttm      REAL,                   -- 市销率(TTM)
    market_cap  REAL,                   -- 总市值(亿)
    float_cap   REAL,                   -- 流通市值(亿)
    PRIMARY KEY (stock_code, date)
);

-- 财务数据表（季报更新）
CREATE TABLE financial (
    stock_code    TEXT NOT NULL,
    report_date   TEXT NOT NULL,         -- 报告期 如 "2024-12-31"
    roe           REAL,                  -- ROE
    roa           REAL,                  -- ROA
    revenue_growth REAL,                 -- 营收同比增长率
    profit_growth  REAL,                 -- 净利润同比增长率
    dividend_yield REAL,                 -- 股息率
    eps           REAL,                  -- 每股收益
    bps           REAL,                  -- 每股净资产
    PRIMARY KEY (stock_code, report_date)
);

-- 数据同步状态表
CREATE TABLE sync_status (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    sync_type     TEXT NOT NULL,         -- "init" / "daily"
    status        TEXT NOT NULL,         -- "running" / "completed" / "failed"
    total_stocks  INTEGER,
    synced_stocks INTEGER,
    start_time    TEXT,
    end_time      TEXT,
    last_stock    TEXT,                  -- 最后处理的股票代码（断点续传）
    error_message TEXT
);

-- 因子配置表
CREATE TABLE factors (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL UNIQUE,
    description     TEXT,
    formula         TEXT NOT NULL,        -- 因子公式表达式
    params          TEXT NOT NULL,        -- JSON: 验证参数
    status          TEXT DEFAULT 'draft', -- draft / validated / archived
    validation_result TEXT,              -- JSON: 验证结果（IC/IR等）
    created_at      TEXT DEFAULT (datetime('now','localtime')),
    updated_at      TEXT DEFAULT (datetime('now','localtime'))
);

-- 因子分析结果表（详细数据，用于绘图）
CREATE TABLE factor_analysis (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    factor_id       INTEGER NOT NULL REFERENCES factors(id),
    analysis_type   TEXT NOT NULL,        -- "ic_series" / "quantile_returns" / "turnover"
    data            TEXT NOT NULL,        -- JSON: 详细数据
    created_at      TEXT DEFAULT (datetime('now','localtime'))
);

-- 回测记录表
CREATE TABLE backtests (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    factor_id       INTEGER NOT NULL REFERENCES factors(id),
    config          TEXT NOT NULL,        -- JSON: 回测配置
    status          TEXT DEFAULT 'pending',
    progress        REAL DEFAULT 0,
    result          TEXT,                -- JSON: 回测结果
    created_at      TEXT DEFAULT (datetime('now','localtime'))
);

-- 交易明细表
CREATE TABLE trades (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    backtest_id     INTEGER NOT NULL REFERENCES backtests(id),
    stock_code      TEXT NOT NULL,
    stock_name      TEXT NOT NULL,
    trade_date      TEXT NOT NULL,
    direction       TEXT NOT NULL,       -- "BUY" / "SELL"
    price           REAL NOT NULL,
    quantity        INTEGER NOT NULL,
    amount          REAL NOT NULL,
    commission      REAL DEFAULT 0,
    slippage_cost   REAL DEFAULT 0,
    stamp_tax       REAL DEFAULT 0,
    pnl             REAL,
    pnl_rate        REAL,
    reason          TEXT
);

-- 每日持仓快照表
CREATE TABLE daily_snapshot (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    backtest_id     INTEGER NOT NULL REFERENCES backtests(id),
    date            TEXT NOT NULL,
    cash            REAL NOT NULL,
    market_value    REAL NOT NULL,
    total_assets    REAL NOT NULL,
    daily_return    REAL,
    cum_return      REAL,
    benchmark_return REAL,
    UNIQUE(backtest_id, date)
);

-- 建立索引加速查询
CREATE INDEX idx_kline_date ON kline_daily(date);
CREATE INDEX idx_kline_code ON kline_daily(stock_code);
CREATE INDEX idx_fundamental_date ON fundamental_daily(date);
CREATE INDEX idx_financial_code ON financial(stock_code);
```

---

## 五、API 设计

### 数据管理 API

```
POST   /api/data/init                    # 触发数据初始化
POST   /api/data/update                  # 触发增量更新
GET    /api/data/status                  # 查询同步状态
GET    /api/data/overview                # 数据概览（股票数、日期范围等）
```

### 股票查询 API

```
GET    /api/stocks/search?q=茅台         # 搜索股票（本地数据库）
GET    /api/stocks/:code/kline?start=20200101&end=20241231  # K线数据
GET    /api/stocks/:code/info            # 股票基础信息
```

### 因子管理 API

```
POST   /api/factors                      # 创建因子
GET    /api/factors                      # 因子列表
GET    /api/factors/:id                  # 因子详情
PUT    /api/factors/:id                  # 更新因子
DELETE /api/factors/:id                  # 删除因子
POST   /api/factors/:id/clone           # 克隆因子
POST   /api/factors/validate-formula     # 校验公式语法（不执行）
GET    /api/factors/templates            # 获取预设因子模板
```

### 因子分析 API

```
POST   /api/analysis/run                 # 执行因子验证（IC/分层/样本外）
GET    /api/analysis/:id/status          # 查询验证进度
GET    /api/analysis/:id/result          # 获取验证结果
GET    /api/analysis/:id/ic-series       # IC时序数据
GET    /api/analysis/:id/quantile-returns # 分层收益数据
POST   /api/analysis/compare             # 多因子对比
```

### 回测 API

```
POST   /api/backtest/run                 # 执行模拟回测
GET    /api/backtest/:id/status          # 查询进度
GET    /api/backtest/:id/result          # 回测结果
GET    /api/backtest/:id/trades          # 交易明细
GET    /api/backtest/:id/equity-curve    # 收益曲线数据
```

---

## 六、页面设计

### 6.1 页面清单

| 页面 | 路由 | 说明 | 优先级 |
|------|------|------|--------|
| 数据管理 | `/data` | 数据状态、初始化、增量更新 | P0 |
| 因子实验室 | `/factor-lab` | 因子公式编辑 + 验证（IC/分层/样本外） | P0 |
| 因子列表 | `/factors` | 所有因子及其验证结果概览 | P0 |
| 因子对比 | `/factor-compare` | 多因子横向对比 | P1 |
| 模拟回测 | `/backtest` | 选因子 → 配参数 → 模拟交易 | P0 |
| 回测结果 | `/backtest/:id` | 收益曲线 + 指标 + 交易明细 | P0 |
| 股票浏览 | `/stocks` | 搜索股票、查看K线（辅助） | P2 |

### 6.2 暗色主题色值

| 用途 | 色值 | 说明 |
|------|------|------|
| 背景主色 | `#141414` | 页面底色 |
| 卡片背景 | `#1f1f1f` | 组件容器 |
| 边框 | `#303030` | 分割线 |
| 主文字 | `#e8e8e8` | 标题正文 |
| 次文字 | `#8c8c8c` | 辅助信息 |
| 主题色 | `#1677ff` | 按钮链接 |
| 上涨色 | `#f5222d` | 红色（A股惯例） |
| 下跌色 | `#52c41a` | 绿色（A股惯例） |
| 因子有效 | `#52c41a` | 绿色 |
| 因子无效 | `#f5222d` | 红色 |
| 因子警告 | `#faad14` | 黄色 |

---

## 七、里程碑计划

### Phase 1 - 数据基座 + 因子引擎 MVP

**目标：数据能进来，因子能算出来**

- [ ] 项目搭建（Python后端 + React前端 + SQLite）
- [ ] 数据初始化脚本（AkShare全A股5年日线导入）
- [ ] 每日增量更新脚本
- [ ] 数据管理页面（状态查看、手动更新）
- [ ] 公式化因子引擎核心（解析器 + 算子库）
- [ ] 因子创建/编辑界面（公式编辑器 + 语法校验）
- [ ] 暗色主题全局样式

### Phase 2 - 因子验证系统

**目标：能科学验证因子有效性**

- [ ] IC/IR 分析模块
- [ ] 分层回测模块（5分组收益）
- [ ] 样本内外对比
- [ ] 因子报告卡生成
- [ ] IC时序图、分层收益图
- [ ] 因子列表 + 验证状态展示

### Phase 3 - 模拟回测 + 因子对比

**目标：能用因子跑模拟交易，能对比因子优劣**

- [ ] 模拟交易回测引擎（含A股交易规则、交易成本）
- [ ] 回测结果展示（收益曲线 + 指标 + 交易明细）
- [ ] 多因子对比页面
- [ ] 预设因子模板（Alpha101 经典子集）
- [ ] 导出报告（CSV/PDF）

### Phase 4 - 完善体验

- [ ] 基本面数据接入（PE/PB/ROE等）
- [ ] 股票浏览页面（搜索、K线图）
- [ ] 因子公式编辑器增强（自动补全、语法高亮）
- [ ] 指数成分股池（沪深300/中证500）
- [ ] 回测历史记录
- [ ] 性能优化（大数据量计算加速）

---

## 八、非功能需求

### 8.1 性能要求

| 指标 | 目标值 |
|------|--------|
| 数据初始化（5年全A股） | < 4小时 |
| 每日增量更新 | < 30分钟 |
| 单因子全市场计算 | < 30秒 |
| IC分析（5年月频） | < 60秒 |
| 分层回测（5年月频） | < 60秒 |
| 模拟回测（Top10, 5年） | < 120秒 |

### 8.2 数据质量

- K线数据校验：价格>0，最高>=最低，成交量>=0
- 异常数据过滤：价格为0或成交量为负的记录自动剔除
- 停牌识别：成交量=0 的交易日标记为停牌
- 复权方式：统一使用前复权（qfq）

### 8.3 兼容性

- 浏览器：Chrome 90+, Edge 90+
- 分辨率：最低 1280x720，推荐 1920x1080
- Python：3.11+
- 操作系统：Windows 10/11

---

## 九、风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| AkShare 接口变更 | 数据获取失败 | 封装独立 service 层；备选 BaoStock |
| 初始化数据量大 | 耗时长 | 断点续传 + 进度显示 |
| 因子公式解析复杂 | 用户写错公式 | 实时语法校验 + 预设模板 + 详细错误提示 |
| 全市场因子计算慢 | 等待时间长 | pandas 向量化计算 + 后台异步 + 进度条 |
| SQLite 并发限制 | 更新和查询冲突 | 读写锁 + WAL 模式 |
| 过拟合 | 用户误以为因子有效 | 强制样本外测试 + 过拟合警告提示 |
| 基本面数据获取 | 免费接口数据不全 | 优先量价因子，基本面数据逐步完善 |

---

## 十、术语表

| 术语 | 说明 |
|------|------|
| **因子 (Factor)** | 能解释股票收益差异的特征，如 PE、动量、波动率等 |
| **Alpha** | 超额收益，即跑赢基准的部分 |
| **IC (Information Coefficient)** | 因子值与未来收益的秩相关系数，衡量因子预测能力 |
| **IR (Information Ratio)** | IC均值/IC标准差，衡量因子稳定性 |
| **分层回测 (Quantile Backtest)** | 按因子值分组回测，验证因子单调性 |
| **多空收益 (Long-Short Return)** | 做多最高组、做空最低组的收益差 |
| **调仓频率 (Rebalance Frequency)** | 重新计算因子并调整持仓的频率 |
| **截面 (Cross-section)** | 同一时间点上所有股票的数据横截面 |
| **时序 (Time-series)** | 单只股票跨时间的数据纵向序列 |
| **过拟合 (Overfitting)** | 因子仅在历史数据上有效，不具备未来预测能力 |
| **前复权 (Forward Adjust)** | 以最新价格为基准调整历史价格，消除除权影响 |

---

*文档版本：v4.0 | 最后更新：2025-05-15*
