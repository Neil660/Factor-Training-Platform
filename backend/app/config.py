"""
配置模块
"""
from pathlib import Path
from pydantic_settings import BaseSettings

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent

# 数据目录
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# 数据库路径
DB_PATH = DATA_DIR / "stock_data.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"


class Settings(BaseSettings):
    """应用配置"""
    # 应用信息
    APP_NAME: str = "StockSelection API"
    APP_VERSION: str = "4.0.0"
    DEBUG: bool = True

    # 数据库
    DATABASE_URL: str = DATABASE_URL

    # 数据同步配置
    SYNC_START_DATE: str = "20200101"  # 数据起始日期
    SYNC_REQUEST_INTERVAL: float = 1.0  # 请求间隔(秒)
    SYNC_BATCH_SIZE: int = 100  # 每批处理股票数

    # 因子计算配置
    FACTOR_CALC_WORKERS: int = 4  # 并行计算线程数

    # 回测配置
    DEFAULT_INITIAL_CAPITAL: float = 100000.0  # 默认初始资金
    DEFAULT_COMMISSION_RATE: float = 0.0003  # 默认佣金费率(万三)
    DEFAULT_SLIPPAGE: float = 0.001  # 默认滑点(0.1%)
    DEFAULT_STAMP_TAX_RATE: float = 0.0005  # 默认印花税(万五)
    RISK_FREE_RATE: float = 0.025  # 无风险利率

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
