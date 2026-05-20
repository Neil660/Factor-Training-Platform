"""
因子分析结果模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from app.database import Base


class FactorAnalysis(Base):
    """因子分析结果表（详细数据，用于绘图）"""
    __tablename__ = "factor_analysis"

    id = Column(Integer, primary_key=True, autoincrement=True)
    factor_id = Column(Integer, ForeignKey("factors.id"), nullable=False, comment="因子ID")
    analysis_type = Column(String(50), nullable=False, comment="分析类型 ic_series/quantile_returns/turnover")
    data = Column(Text, nullable=False, comment="JSON: 详细数据")
    created_at = Column(DateTime, default=datetime.now)

    def __repr__(self):
        return f"<FactorAnalysis {self.factor_id} {self.analysis_type}>"
