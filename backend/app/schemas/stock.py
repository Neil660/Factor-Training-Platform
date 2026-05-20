"""
股票相关Schema
"""
from typing import Optional, List
from pydantic import BaseModel


class StockBase(BaseModel):
    """股票基础信息"""
    code: str
    name: str
    market: str
    industry: Optional[str] = None
    list_date: Optional[str] = None
    is_st: int = 0


class StockSearchResult(StockBase):
    """股票搜索结果"""
    class Config:
        from_attributes = True


class KlineData(BaseModel):
    """K线数据"""
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: float
    amount: float
    turnover: Optional[float] = None
    pct_change: Optional[float] = None
    amplitude: Optional[float] = None


class StockQuote(StockBase):
    """股票行情"""
    price: float
    change: float
    change_percent: float
    volume: float
    amount: float
    pe: Optional[float] = None
    pb: Optional[float] = None
    market_cap: Optional[float] = None


class FundamentalData(BaseModel):
    """基本面数据"""
    pe_ttm: Optional[float] = None
    pb: Optional[float] = None
    ps_ttm: Optional[float] = None
    market_cap: Optional[float] = None
    float_cap: Optional[float] = None
    roe: Optional[float] = None
    roa: Optional[float] = None
    revenue_growth: Optional[float] = None
    profit_growth: Optional[float] = None
    dividend_yield: Optional[float] = None
