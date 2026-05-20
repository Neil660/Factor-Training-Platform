"""
因子相关Schema
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel


class FactorParams(BaseModel):
    """因子验证参数"""
    stock_pool: str = "all_a"  # 股票池
    rebalance_freq: str = "monthly"  # 调仓周期 daily/weekly/monthly
    n_quantiles: int = 5  # 分组数量
    benchmark: str = "000300"  # 基准指数
    in_sample_start: Optional[str] = None  # 样本内开始
    in_sample_end: Optional[str] = None  # 样本内结束
    out_sample_start: Optional[str] = None  # 样本外开始
    out_sample_end: Optional[str] = None  # 样本外结束


class ValidationResult(BaseModel):
    """验证结果"""
    ic_mean: Optional[float] = None
    ic_std: Optional[float] = None
    ir: Optional[float] = None
    ic_positive_rate: Optional[float] = None
    long_short_return: Optional[float] = None
    monotonicity: Optional[bool] = None
    in_sample_ic: Optional[float] = None
    out_sample_ic: Optional[float] = None
    rating: Optional[int] = None  # 1-5星


class FactorCreate(BaseModel):
    """创建因子请求"""
    name: str
    description: Optional[str] = None
    formula: str
    params: FactorParams = FactorParams()


class FactorUpdate(BaseModel):
    """更新因子请求"""
    name: Optional[str] = None
    description: Optional[str] = None
    formula: Optional[str] = None
    params: Optional[FactorParams] = None


class FactorResponse(BaseModel):
    """因子响应"""
    id: int
    name: str
    description: Optional[str] = None
    formula: str
    params: FactorParams
    status: str = "draft"
    validation_result: Optional[ValidationResult] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FactorTemplate(BaseModel):
    """因子模板"""
    name: str
    description: str
    formula: str
    category: str  # 动量/反转/量价/估值 等


class FormulaValidation(BaseModel):
    """公式校验结果"""
    valid: bool
    error_message: Optional[str] = None
    parsed_variables: List[str] = []  # 使用的变量
    parsed_operators: List[str] = []  # 使用的算子
