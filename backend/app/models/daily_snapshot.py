"""
每日持仓快照模型
"""
from sqlalchemy import Column, Integer, Float, String, UniqueConstraint, ForeignKey
from app.database import Base


class DailySnapshot(Base):
    """每日持仓快照表"""
    __tablename__ = "daily_snapshot"

    id = Column(Integer, primary_key=True, autoincrement=True)
    backtest_id = Column(Integer, ForeignKey("backtests.id"), nullable=False, comment="回测ID")
    date = Column(String(10), nullable=False, comment="日期")
    cash = Column(Float, nullable=False, comment="现金")
    market_value = Column(Float, nullable=False, comment="持仓市值")
    total_assets = Column(Float, nullable=False, comment="总资产")
    daily_return = Column(Float, comment="当日收益率")
    cum_return = Column(Float, comment="累计收益率")
    benchmark_return = Column(Float, comment="基准收益率")

    __table_args__ = (
        UniqueConstraint("backtest_id", "date"),
        {"comment": "每日持仓快照"},
    )

    def __repr__(self):
        return f"<DailySnapshot {self.backtest_id} {self.date}>"
