"""
交易明细模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey
from app.database import Base


class Trade(Base):
    """交易明细表"""
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    backtest_id = Column(Integer, ForeignKey("backtests.id"), nullable=False, comment="回测ID")
    stock_code = Column(String(10), nullable=False, comment="股票代码")
    stock_name = Column(String(50), nullable=False, comment="股票名称")
    trade_date = Column(String(10), nullable=False, comment="交易日期")
    direction = Column(String(10), nullable=False, comment="方向 BUY/SELL")
    price = Column(Float, nullable=False, comment="成交价格")
    quantity = Column(Integer, nullable=False, comment="成交数量")
    amount = Column(Float, nullable=False, comment="成交金额")
    commission = Column(Float, default=0, comment="佣金")
    slippage_cost = Column(Float, default=0, comment="滑点成本")
    stamp_tax = Column(Float, default=0, comment="印花税")
    pnl = Column(Float, comment="盈亏金额")
    pnl_rate = Column(Float, comment="盈亏比例")
    reason = Column(String(50), comment="交易原因")
    created_at = Column(DateTime, default=datetime.now)

    def __repr__(self):
        return f"<Trade {self.id} {self.stock_code} {self.direction}>"
