"""
回测相关Schema
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class TradeRules(BaseModel):
    """交易规则"""
    commission_rate: float = 0.0003  # 佣金费率
    slippage: float = 0.001  # 滑点
    stamp_tax_rate: float = 0.0005  # 印花税
    position_sizing: str = "equal_weight"  # equal_weight/equal_amount
    max_positions: int = 10  # 最大持仓数


class BacktestConfig(BaseModel):
    """回测配置"""
    factor_id: int
    stock_pool: str = "all_a"
    start_date: str
    end_date: str
    initial_capital: float = 100000
    rebalance_freq: str = "monthly"
    select_method: str = "top_n"  # top_n/bottom_n
    top_n: int = 10
    trade_rules: TradeRules = TradeRules()


class BacktestRequest(BaseModel):
    """回测请求"""
    config: BacktestConfig


class BacktestMetrics(BaseModel):
    """回测指标"""
    total_return: float
    annual_return: float
    max_drawdown: float
    sharpe_ratio: float
    calmar_ratio: float
    sortino_ratio: float
    win_rate: float
    profit_loss_ratio: float
    trade_count: int
    total_commission: float
    total_slippage: float
    total_stamp_tax: float


class BacktestStatus(BaseModel):
    """回测状态"""
    backtest_id: int
    status: str  # pending/running/completed/failed
    progress: float  # 0-100


class BacktestResult(BaseModel):
    """回测结果"""
    backtest_id: int
    config: BacktestConfig
    metrics: BacktestMetrics
    status: str


class TradeRecord(BaseModel):
    """交易记录"""
    id: int
    stock_code: str
    stock_name: str
    trade_date: str
    direction: str  # BUY/SELL
    price: float
    quantity: int
    amount: float
    commission: float
    slippage_cost: float
    stamp_tax: float
    pnl: Optional[float] = None
    pnl_rate: Optional[float] = None
    reason: Optional[str] = None

    class Config:
        from_attributes = True


class EquityCurvePoint(BaseModel):
    """收益曲线数据点"""
    date: str
    total_assets: float
    daily_return: float
    cum_return: float
    benchmark_return: Optional[float] = None
