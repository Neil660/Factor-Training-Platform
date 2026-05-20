"""
回测记录模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, Text, DateTime, ForeignKey
from app.database import Base


class Backtest(Base):
    """回测记录表"""
    __tablename__ = "backtests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    factor_id = Column(Integer, ForeignKey("factors.id"), nullable=False, comment="因子ID")
    config = Column(Text, nullable=False, comment="JSON: 回测配置")
    status = Column(String(20), default="pending", comment="状态 pending/running/completed/failed")
    progress = Column(Float, default=0, comment="进度 0-100")
    result = Column(Text, comment="JSON: 回测结果")
    created_at = Column(DateTime, default=datetime.now)

    def __repr__(self):
        return f"<Backtest {self.id} {self.status}>"
