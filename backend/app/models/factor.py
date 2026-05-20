"""
因子配置模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from app.database import Base


class Factor(Base):
    """因子配置表"""
    __tablename__ = "factors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True, comment="因子名称")
    description = Column(Text, comment="因子描述")
    formula = Column(Text, nullable=False, comment="因子公式表达式")
    params = Column(Text, nullable=False, comment="JSON: 验证参数")
    status = Column(String(20), default="draft", comment="状态 draft/validated/archived")
    validation_result = Column(Text, comment="JSON: 验证结果（IC/IR等）")
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f"<Factor {self.id} {self.name}>"
