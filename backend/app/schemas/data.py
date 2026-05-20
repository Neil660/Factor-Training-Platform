"""
数据同步相关Schema
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class SyncStatusResponse(BaseModel):
    """同步状态响应"""
    id: int
    sync_type: str
    status: str
    total_stocks: Optional[int] = None
    synced_stocks: Optional[int] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    last_stock: Optional[str] = None
    error_message: Optional[str] = None
    progress: float = 0  # 0-100

    class Config:
        from_attributes = True


class DataOverview(BaseModel):
    """数据概览"""
    stock_count: int  # 股票总数
    kline_count: int  # K线记录数
    date_range: tuple  # (最早日期, 最晚日期)
    db_size_mb: float  # 数据库大小(MB)
    last_update: Optional[datetime] = None


class SyncRequest(BaseModel):
    """同步请求"""
    force: bool = False  # 是否强制重新下载
    years: int = 5  # 数据年数，可选 1/2/3/5


class SyncProgress(BaseModel):
    """同步进度"""
    status: str  # running/completed/failed
    total_stocks: int
    synced_stocks: int
    current_stock: Optional[str] = None
    progress: float  # 0-100
    elapsed_time: float  # 已用时间(秒)
    estimated_remaining: Optional[float] = None  # 预计剩余时间(秒)
