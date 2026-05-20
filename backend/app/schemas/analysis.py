"""
因子分析相关Schema
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class AnalysisRequest(BaseModel):
    """因子分析请求"""
    factor_id: int
    start_date: str
    end_date: str
    stock_pool: str = "all_a"
    n_quantiles: int = 5
    rebalance_freq: str = "monthly"


class ICDataPoint(BaseModel):
    """IC数据点"""
    date: str
    ic: float


class QuantileReturn(BaseModel):
    """分层收益"""
    group: int  # 1-5
    annual_return: float
    cum_return: float


class InOutSampleResult(BaseModel):
    """样本内外对比结果"""
    in_sample: Dict[str, float]
    out_sample: Dict[str, float]
    overfitting_warning: bool = False
    warning_message: Optional[str] = None


class AnalysisResult(BaseModel):
    """因子分析结果"""
    factor_id: int
    factor_name: str
    # 核心指标
    ic_mean: float
    ic_std: float
    ir: float
    ic_positive_rate: float
    # 分层收益
    long_short_annual: float
    quantile_returns: List[QuantileReturn]
    # 单调性
    monotonicity: bool
    # 因子换手率
    turnover_rate: float
    # 样本内外
    in_out_sample: Optional[InOutSampleResult] = None
    # 评级
    rating: int  # 1-5星
    # IC时序数据
    ic_series: List[ICDataPoint]


class AnalysisStatus(BaseModel):
    """分析状态"""
    factor_id: int
    status: str  # pending/running/completed/failed
    progress: float  # 0-100


class FactorCompareRequest(BaseModel):
    """因子对比请求"""
    factor_ids: List[int]
    start_date: str
    end_date: str


class FactorCompareResult(BaseModel):
    """因子对比结果"""
    factors: List[Dict[str, Any]]  # 每个因子的核心指标
