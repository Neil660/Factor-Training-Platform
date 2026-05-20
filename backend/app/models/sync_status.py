"""
数据同步状态模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime
from app.database import Base


class SyncStatus(Base):
    """数据同步状态表"""
    __tablename__ = "sync_status"

    id = Column(Integer, primary_key=True, autoincrement=True)
    sync_type = Column(String(20), nullable=False, comment="同步类型 init/daily")
    status = Column(String(20), nullable=False, comment="状态 running/completed/failed")
    total_stocks = Column(Integer, comment="总股票数")
    synced_stocks = Column(Integer, comment="已同步股票数")
    start_time = Column(DateTime, comment="开始时间")
    end_time = Column(DateTime, comment="结束时间")
    last_stock = Column(String(10), comment="最后处理的股票代码（断点续传）")
    error_message = Column(String(500), comment="错误信息")

    def __repr__(self):
        return f"<SyncStatus {self.sync_type} {self.status}>"
