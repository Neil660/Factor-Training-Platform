"""
因子计算引擎
基于公式化表达式计算因子值

核心功能：
- 解析因子公式
- 加载数据
- 计算全市场因子值
"""
import json
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import SHARD_MODELS, get_shard_model, FundamentalDaily, Financial, Stock
from app.utils.sharding import get_shard_tables_for_codes
from app.utils.formula_parser import FormulaParser
from app.utils.operators import OPERATORS


class FactorEngine:
    """因子计算引擎"""

    def __init__(self):
        self.parser = FormulaParser()
        self.db = SessionLocal()

    def calculate_factor(
        self,
        formula: str,
        stock_pool: str = "all_a",
        start_date: str = None,
        end_date: str = None
    ) -> pd.DataFrame:
        """
        计算因子值

        Args:
            formula: 因子公式表达式
            stock_pool: 股票池 all_a/sh300/zz500
            start_date: 开始日期 YYYY-MM-DD
            end_date: 结束日期 YYYY-MM-DD

        Returns:
            因子值DataFrame (index=日期, columns=股票代码)
        """
        # 1. 获取股票池
        stock_codes = self._get_stock_pool(stock_pool)

        # 2. 加载数据
        data = self._load_data(stock_codes, start_date, end_date)

        # 3. 计算因子值
        factor_values = self.parser.evaluate(formula, data)

        return factor_values

    def _get_stock_pool(self, pool_type: str) -> List[str]:
        """
        获取股票池

        Args:
            pool_type: 股票池类型

        Returns:
            股票代码列表
        """
        if pool_type == "all_a":
            stocks = self.db.query(Stock.code).filter(Stock.is_st == 0).all()
        elif pool_type == "sh300":
            # 沪深300（简化：取上海市场前300只）
            stocks = self.db.query(Stock.code).filter(
                Stock.market == "SH",
                Stock.is_st == 0
            ).limit(300).all()
        elif pool_type == "zz500":
            # 中证500（简化：取500只）
            stocks = self.db.query(Stock.code).filter(Stock.is_st == 0).limit(500).all()
        else:
            stocks = self.db.query(Stock.code).filter(Stock.is_st == 0).all()

        return [s.code for s in stocks]

    def _load_data(
        self,
        stock_codes: List[str],
        start_date: str = None,
        end_date: str = None
    ) -> Dict[str, pd.DataFrame]:
        """
        加载数据

        Args:
            stock_codes: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            数据字典 {'close': DataFrame, 'open': DataFrame, ...}
        """
        # 按分表查询K线数据
        table_codes_map = get_shard_tables_for_codes(stock_codes)
        klines = []
        for table_name, codes in table_codes_map.items():
            model = None
            for m in SHARD_MODELS:
                if m.__tablename__ == table_name:
                    model = m
                    break
            if model is None:
                continue
            query = self.db.query(model).filter(
                model.stock_code.in_(codes)
            )
            if start_date:
                query = query.filter(model.date >= start_date)
            if end_date:
                query = query.filter(model.date <= end_date)
            klines.extend(query.all())

        # 转换为DataFrame
        records = []
        for k in klines:
            records.append({
                'date': k.date,
                'stock_code': k.stock_code,
                'open': k.open,
                'close': k.close,
                'high': k.high,
                'low': k.low,
                'volume': k.volume,
                'amount': k.amount,
                'turnover': k.turnover or 0,
                'pct_change': k.pct_change or 0,
            })

        if not records:
            raise ValueError("没有找到K线数据")

        df = pd.DataFrame(records)

        # 转换为pivot格式 (index=date, columns=stock_code)
        data = {}
        for field in ['open', 'close', 'high', 'low', 'volume', 'amount', 'turnover', 'pct_change']:
            pivot = df.pivot(index='date', columns='stock_code', values=field)
            pivot = pivot.sort_index()
            data[field] = pivot

        # 加载基本面数据
        fundamentals = self._load_fundamentals(stock_codes, start_date, end_date)
        data.update(fundamentals)

        return data

    def _load_fundamentals(
        self,
        stock_codes: List[str],
        start_date: str = None,
        end_date: str = None
    ) -> Dict[str, pd.DataFrame]:
        """
        加载基本面数据

        Args:
            stock_codes: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            基本面数据字典
        """
        query = self.db.query(FundamentalDaily).filter(
            FundamentalDaily.stock_code.in_(stock_codes)
        )
        if start_date:
            query = query.filter(FundamentalDaily.date >= start_date)
        if end_date:
            query = query.filter(FundamentalDaily.date <= end_date)

        fundamentals = query.all()

        records = []
        for f in fundamentals:
            records.append({
                'date': f.date,
                'stock_code': f.stock_code,
                'pe': f.pe_ttm or 0,
                'pb': f.pb or 0,
                'ps': f.ps_ttm or 0,
                'market_cap': f.market_cap or 0,
                'float_cap': f.float_cap or 0,
            })

        if not records:
            # 如果没有基本面数据，返回空DataFrame
            return {
                'pe': pd.DataFrame(),
                'pb': pd.DataFrame(),
                'ps': pd.DataFrame(),
                'market_cap': pd.DataFrame(),
                'float_cap': pd.DataFrame(),
            }

        df = pd.DataFrame(records)

        data = {}
        for field in ['pe', 'pb', 'ps', 'market_cap', 'float_cap']:
            pivot = df.pivot(index='date', columns='stock_code', values=field)
            pivot = pivot.sort_index()
            data[field] = pivot

        return data

    def validate_formula(self, formula: str) -> dict:
        """
        验证公式语法

        Args:
            formula: 因子公式

        Returns:
            {'valid': bool, 'variables': [...], 'operators': [...]}
        """
        try:
            result = self.parser.validate(formula)
            return {
                'valid': True,
                'variables': result['variables'],
                'operators': result['operators']
            }
        except Exception as e:
            return {
                'valid': False,
                'error': str(e)
            }
