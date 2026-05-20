"""
财务数据模型
"""
from sqlalchemy import Column, String, Float, PrimaryKeyConstraint
from app.database import Base


class Financial(Base):
    """财务数据表（季报更新）"""
    __tablename__ = "financial"

    stock_code = Column(String(10), nullable=False, comment="股票代码")
    report_date = Column(String(10), nullable=False, comment="报告期 YYYY-MM-DD")
    roe = Column(Float, comment="净资产收益率 ROE")
    roa = Column(Float, comment="总资产收益率 ROA")
    revenue_growth = Column(Float, comment="营收同比增长率")
    profit_growth = Column(Float, comment="净利润同比增长率")
    dividend_yield = Column(Float, comment="股息率")
    eps = Column(Float, comment="每股收益")
    bps = Column(Float, comment="每股净资产")

    __table_args__ = (
        PrimaryKeyConstraint("stock_code", "report_date"),
        {"comment": "财务数据"},
    )

    def __repr__(self):
        return f"<Financial {self.stock_code} {self.report_date}>"
