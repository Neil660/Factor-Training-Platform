"""
每日估值指标模型
"""
from sqlalchemy import Column, String, Float, PrimaryKeyConstraint
from app.database import Base


class FundamentalDaily(Base):
    """每日估值指标表（PE/PB/市值等）"""
    __tablename__ = "fundamental_daily"

    stock_code = Column(String(10), nullable=False, comment="股票代码")
    date = Column(String(10), nullable=False, comment="日期 YYYY-MM-DD")
    pe_ttm = Column(Float, comment="市盈率(TTM)")
    pb = Column(Float, comment="市净率")
    ps_ttm = Column(Float, comment="市销率(TTM)")
    market_cap = Column(Float, comment="总市值(亿)")
    float_cap = Column(Float, comment="流通市值(亿)")

    __table_args__ = (
        PrimaryKeyConstraint("stock_code", "date"),
        {"comment": "每日估值指标"},
    )

    def __repr__(self):
        return f"<FundamentalDaily {self.stock_code} {self.date}>"
