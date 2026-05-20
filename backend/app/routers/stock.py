"""
股票查询API
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Stock, get_shard_model, FundamentalDaily, Financial
from app.schemas.stock import StockSearchResult, KlineData, StockQuote, FundamentalData

router = APIRouter()


@router.get("/search", response_model=List[StockSearchResult], summary="搜索股票")
async def search_stocks(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    """
    搜索股票（本地数据库）
    - 支持代码或名称模糊搜索
    """
    stocks = db.query(Stock).filter(
        (Stock.code.contains(q)) | (Stock.name.contains(q))
    ).limit(20).all()
    return stocks


@router.get("/{code}/info", response_model=StockSearchResult, summary="股票基础信息")
async def get_stock_info(code: str, db: Session = Depends(get_db)):
    """
    获取股票基础信息
    """
    stock = db.query(Stock).filter(Stock.code == code).first()
    if not stock:
        return {"error": "Stock not found"}
    return stock


@router.get("/{code}/kline", response_model=List[KlineData], summary="K线数据")
async def get_kline(
    code: str,
    start: Optional[str] = None,
    end: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    获取K线数据（本地数据库）
    - start: 开始日期 YYYY-MM-DD
    - end: 结束日期 YYYY-MM-DD
    """
    KlineModel = get_shard_model(code)
    query = db.query(KlineModel).filter(KlineModel.stock_code == code)
    if start:
        query = query.filter(KlineModel.date >= start)
    if end:
        query = query.filter(KlineModel.date <= end)
    return query.order_by(KlineModel.date).all()


@router.get("/{code}/fundamental", response_model=FundamentalData, summary="基本面数据")
async def get_fundamental(code: str, db: Session = Depends(get_db)):
    """
    获取最新基本面数据
    """
    # 获取最新估值数据
    fundamental = db.query(FundamentalDaily).filter(
        FundamentalDaily.stock_code == code
    ).order_by(FundamentalDaily.date.desc()).first()

    # 获取最新财务数据
    financial = db.query(Financial).filter(
        Financial.stock_code == code
    ).order_by(Financial.report_date.desc()).first()

    result = {}
    if fundamental:
        result.update({
            "pe_ttm": fundamental.pe_ttm,
            "pb": fundamental.pb,
            "ps_ttm": fundamental.ps_ttm,
            "market_cap": fundamental.market_cap,
            "float_cap": fundamental.float_cap,
        })
    if financial:
        result.update({
            "roe": financial.roe,
            "roa": financial.roa,
            "revenue_growth": financial.revenue_growth,
            "profit_growth": financial.profit_growth,
            "dividend_yield": financial.dividend_yield,
        })

    return result
