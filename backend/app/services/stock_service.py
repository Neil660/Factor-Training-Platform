"""
股票查询服务
"""
from typing import List, Optional
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Stock, get_shard_model, FundamentalDaily, Financial


class StockService:
    """股票查询服务"""

    def __init__(self):
        self.db = SessionLocal()

    def search(self, keyword: str, limit: int = 20) -> List[dict]:
        """
        搜索股票

        Args:
            keyword: 关键词（代码或名称）
            limit: 返回数量限制

        Returns:
            股票列表
        """
        stocks = self.db.query(Stock).filter(
            (Stock.code.contains(keyword)) | (Stock.name.contains(keyword))
        ).limit(limit).all()

        return [
            {
                "code": s.code,
                "name": s.name,
                "market": s.market,
                "industry": s.industry,
                "list_date": s.list_date,
                "is_st": s.is_st
            }
            for s in stocks
        ]

    def get_info(self, code: str) -> Optional[dict]:
        """
        获取股票基础信息

        Args:
            code: 股票代码

        Returns:
            股票信息
        """
        stock = self.db.query(Stock).filter(Stock.code == code).first()
        if not stock:
            return None

        return {
            "code": stock.code,
            "name": stock.name,
            "market": stock.market,
            "industry": stock.industry,
            "list_date": stock.list_date,
            "is_st": stock.is_st
        }

    def get_kline(
        self,
        code: str,
        start_date: str = None,
        end_date: str = None
    ) -> List[dict]:
        """
        获取K线数据

        Args:
            code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            K线数据列表
        """
        KlineModel = get_shard_model(code)
        query = self.db.query(KlineModel).filter(KlineModel.stock_code == code)

        if start_date:
            query = query.filter(KlineModel.date >= start_date)
        if end_date:
            query = query.filter(KlineModel.date <= end_date)

        klines = query.order_by(KlineModel.date).all()

        return [
            {
                "date": k.date,
                "open": k.open,
                "close": k.close,
                "high": k.high,
                "low": k.low,
                "volume": k.volume,
                "amount": k.amount,
                "turnover": k.turnover,
                "pct_change": k.pct_change,
                "amplitude": k.amplitude
            }
            for k in klines
        ]

    def get_fundamental(self, code: str) -> dict:
        """
        获取基本面数据

        Args:
            code: 股票代码

        Returns:
            基本面数据
        """
        # 获取最新估值数据
        fundamental = self.db.query(FundamentalDaily).filter(
            FundamentalDaily.stock_code == code
        ).order_by(FundamentalDaily.date.desc()).first()

        # 获取最新财务数据
        financial = self.db.query(Financial).filter(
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
