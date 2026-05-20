"""
数据库连接模块
"""
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import DATABASE_URL


# 创建引擎
engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False},
)


# SQLite 性能优化 PRAGMA
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")          # WAL模式，提升并发性能
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA synchronous=NORMAL")         # 降低同步级别，提升写入速度
    cursor.execute("PRAGMA cache_size=-64000")          # 64MB 缓存
    cursor.execute("PRAGMA temp_store=MEMORY")          # 临时表存内存
    cursor.execute("PRAGMA mmap_size=268435456")        # 256MB 内存映射
    # 注意：page_size 只能在数据库创建时或 VACUUM 后设置，已有数据库上无效，故移除
    cursor.close()


# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# 基础模型类
class Base(DeclarativeBase):
    pass


# 依赖注入：获取数据库会话
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """初始化数据库（创建所有表）"""
    from app.models import (
        Stock, SHARD_MODELS, FundamentalDaily, Financial,
        SyncStatus, Factor, FactorAnalysis, Backtest,
        Trade, DailySnapshot,
    )
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully")
