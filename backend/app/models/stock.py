"""
股票基础信息模型
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime
from app.database import Base


class Stock(Base):
    """股票基础信息表"""
    __tablename__ = "stocks"

    code = Column(String(10), primary_key=True, comment="股票代码")
    name = Column(String(50), nullable=False, comment="股票名称")
    market = Column(String(5), nullable=False, comment="市场 SH/SZ")
    industry = Column(String(50), comment="所属行业")
    list_date = Column(String(10), comment="上市日期")
    is_st = Column(Integer, default=0, comment="是否ST 0=否 1=是")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f"<Stock {self.code} {self.name}>"
