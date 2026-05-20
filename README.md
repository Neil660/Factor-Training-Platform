# 因子选股平台 StockSelection v4.0

公式化因子定义 · IC/IR分析 · 分层回测 · 模拟交易

## 功能特性

- **数据管理** — 全A股5年日线数据本地化存储，AkShare数据源
- **公式化因子引擎** — Alpha101风格的因子定义，支持rank/ts_mean/delta等算子
- **因子验证** — IC/IR分析、分层回测(5组)、样本内外对比、过拟合检测
- **模拟交易回测** — A股交易规则、交易成本计算、收益曲线展示
- **因子对比** — 多因子横向对比，选择最优因子

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | React 18 + TypeScript + Ant Design 5 (暗色主题) + ECharts 5 |
| 后端 | Python 3.11+ + FastAPI + SQLAlchemy |
| 数据库 | SQLite + WAL模式 |
| 数据源 | AkShare (全A股数据) |
| 因子分析 | pandas + numpy + scipy |
| 构建 | pnpm monorepo + Vite |

## 项目结构

```
StockSelection/
├── backend/                    # Python后端
│   ├── app/
│   │   ├── main.py            # FastAPI入口
│   │   ├── config.py          # 配置
│   │   ├── database.py        # 数据库连接
│   │   ├── models/            # SQLAlchemy模型
│   │   ├── services/          # 业务逻辑
│   │   │   ├── data_sync.py       # 数据同步(AkShare)
│   │   │   ├── factor_engine.py   # 因子计算引擎
│   │   │   ├── factor_analysis.py # 因子分析(IC/IR/分层)
│   │   │   ├── backtest_engine.py # 回测引擎
│   │   │   └── stock_service.py   # 股票查询
│   │   ├── routers/           # API路由
│   │   ├── schemas/           # Pydantic模型
│   │   └── utils/             # 工具函数
│   │       ├── formula_parser.py  # 公式解析器
│   │       ├── operators.py       # 因子算子库
│   │       └── a_stock_rules.py   # A股交易规则
│   ├── data/                  # SQLite数据库
│   └── requirements.txt
├── packages/
│   ├── client/                # React前端
│   │   ├── src/
│   │   │   ├── components/
│   │   │   │   ├── FactorEditor/  # 公式编辑器
│   │   │   │   ├── ICChart/       # IC时序图
│   │   │   │   ├── QuantileChart/ # 分层收益图
│   │   │   │   └── EquityCurve/   # 收益曲线
│   │   │   ├── pages/
│   │   │   │   ├── DataManage/    # 数据管理
│   │   │   │   ├── FactorLab/     # 因子实验室
│   │   │   │   ├── FactorList/    # 因子列表
│   │   │   │   ├── FactorCompare/ # 因子对比
│   │   │   │   ├── BacktestRun/   # 回测执行
│   │   │   │   └── BacktestResult/# 回测结果
│   │   │   └── services/api.ts
│   │   └── vite.config.ts
├── scripts/
│   ├── init_data.py           # 数据初始化脚本
│   └── daily_update.py        # 每日增量更新
└── docs/
    └── PRD.md                 # 产品需求文档
```

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- pnpm 8+

### 安装

```bash
# 克隆项目
git clone <repo-url>
cd StockSelection

# 安装Python依赖
cd backend
pip install -r requirements.txt

# 安装前端依赖
cd ../
pnpm install
```

### 初始化数据

```bash
# 初始化全A股数据（首次运行，约2-4小时）
python scripts/init_data.py

# 或强制重新下载
python scripts/init_data.py --force
```

也可以通过前端页面初始化数据，支持选择数据年数（近1年/2年/3年/5年）。

### 启动服务

**方式一：一键启动（推荐）**

```bash
pnpm dev:all
```

前端日志带 `[前端]` 前缀（青色），后端日志带 `[后端]` 前缀（绿色），Ctrl+C 同时停止。

**方式二：分别启动**

```bash
# 启动Python后端
cd backend
uvicorn app.main:app --reload --port 8000

# 启动前端（新终端）
pnpm dev
```

**方式三：使用脚本**

```bash
# Windows
start.bat

# Linux/macOS
./start.sh
```

启动后访问 http://localhost:5173

### 每日更新

```bash
# 手动增量更新
python scripts/daily_update.py

# 或设置定时任务（Windows任务计划程序 / cron）
# 建议每个交易日15:30运行
```

## 核心功能

### 公式化因子引擎

支持Alpha101风格的因子定义：

```python
# 动量反转因子
rank(ts_rank(sign(delta(log(volume), 1)), 5))

# 量价相关性因子
-1 * ts_corr(open, volume, 10)

# 价格位置因子
(close - ts_min(low, 12)) / (ts_max(high, 12) - ts_min(low, 12) + 1e-8)

# 低PE高ROE复合因子
rank(1/pe) * 0.5 + rank(roe) * 0.5
```

### 支持的算子

| 类别 | 算子 | 说明 |
|------|------|------|
| 横截面 | rank, zscore, quantile | 截面排名/标准化/分组 |
| 时序 | delay, delta, ts_mean, ts_std | 延迟/差分/均值/标准差 |
| 时序 | ts_min, ts_max, ts_rank, ts_sum | 最小/最大/排名/求和 |
| 时序 | ts_corr, ts_cov, decay_linear | 相关/协方差/衰减加权 |
| 数学 | abs, log, sign, pow | 绝对值/对数/符号/幂 |
| 条件 | if_else | 条件选择 |

### 因子验证指标

| 指标 | 说明 | 有效标准 |
|------|------|---------|
| IC均值 | 因子与未来收益的相关性 | > 0.03 |
| IR | IC均值/IC标准差 | > 0.5 |
| IC>0占比 | 方向稳定性 | > 50% |
| 多空年化 | 最高组-最低组收益 | > 10% |
| 单调性 | 分层收益是否单调递增 | 是 |

### A股交易规则

- 涨跌停：主板10%，创业板/科创板20%，北交所30%
- 一字涨停无法买入，跌停无法卖出
- 停牌识别（成交量=0）
- 交易成本：佣金万三、滑点0.1%、印花税万五（卖出）

## API文档

启动后端后访问 http://localhost:8000/docs 查看Swagger API文档

## 开源参考

- [WorldQuant Alpha101](https://arxiv.org/abs/1512.01236) — 经典因子库
- [Qlib](https://github.com/microsoft/qlib) — 微软AI因子挖掘平台
- [Alphalens](https://github.com/quantopian/alphalens) — 因子分析库
- [AkShare](https://github.com/akfamily/akshare) — A股数据接口
- [Backtrader](https://github.com/mementum/backtrader) — 回测框架

## License

MIT
