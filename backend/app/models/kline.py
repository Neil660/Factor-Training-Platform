"""
日线行情数据模型（分表）
按 stock_code 哈希分 16 张子表
"""
from sqlalchemy import Column, String, Float, PrimaryKeyConstraint
from app.database import Base
from app.utils.sharding import SHARD_COUNT, get_shard_table, get_shard_index


class KlineDailyBase:
    """K线数据基础字段（不绑定表）"""
    stock_code = Column(String(10), nullable=False, comment="股票代码")
    date = Column(String(10), nullable=False, comment="日期 YYYY-MM-DD")
    open = Column(Float, nullable=False, comment="开盘价")
    close = Column(Float, nullable=False, comment="收盘价")
    high = Column(Float, nullable=False, comment="最高价")
    low = Column(Float, nullable=False, comment="最低价")
    volume = Column(Float, nullable=False, comment="成交量(手)")
    amount = Column(Float, nullable=False, comment="成交额(元)")
    turnover = Column(Float, comment="换手率(%)")
    pct_change = Column(Float, comment="涨跌幅(%)")
    amplitude = Column(Float, comment="振幅(%)")

    __table_args__ = (
        PrimaryKeyConstraint("stock_code", "date"),
        {"comment": "日线行情数据"},
    )


# 动态创建 16 张子表模型
def _create_shard_model(index: int):
    table_name = f"kline_daily_{index:02d}"
    attrs = {
        '__tablename__': table_name,
        '__table_args__': (
            PrimaryKeyConstraint("stock_code", "date"),
            {"comment": f"日线行情数据分表 {index:02d}"},
        ),
    }
    model = type(f'KlineDaily{index:02d}', (KlineDailyBase, Base), attrs)
    return model


# 创建所有子表模型
KlineDaily00 = _create_shard_model(0)
KlineDaily01 = _create_shard_model(1)
KlineDaily02 = _create_shard_model(2)
KlineDaily03 = _create_shard_model(3)
KlineDaily04 = _create_shard_model(4)
KlineDaily05 = _create_shard_model(5)
KlineDaily06 = _create_shard_model(6)
KlineDaily07 = _create_shard_model(7)
KlineDaily08 = _create_shard_model(8)
KlineDaily09 = _create_shard_model(9)
KlineDaily10 = _create_shard_model(10)
KlineDaily11 = _create_shard_model(11)
KlineDaily12 = _create_shard_model(12)
KlineDaily13 = _create_shard_model(13)
KlineDaily14 = _create_shard_model(14)
KlineDaily15 = _create_shard_model(15)

# 子表模型列表，按索引排列
SHARD_MODELS = [
    KlineDaily00, KlineDaily01, KlineDaily02, KlineDaily03,
    KlineDaily04, KlineDaily05, KlineDaily06, KlineDaily07,
    KlineDaily08, KlineDaily09, KlineDaily10, KlineDaily11,
    KlineDaily12, KlineDaily13, KlineDaily14, KlineDaily15,
]


def get_shard_model(stock_code: str):
    """根据股票代码获取对应的子表模型"""
    index = get_shard_index(stock_code)
    return SHARD_MODELS[index]


def get_shard_model_by_table(table_name: str):
    """根据表名获取子表模型"""
    for model in SHARD_MODELS:
        if model.__tablename__ == table_name:
            return model
    return None
