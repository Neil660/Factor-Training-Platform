"""
kline_daily 分表工具
按 stock_code 哈希分 16 张子表
"""
import hashlib

SHARD_COUNT = 16


def get_shard_index(stock_code: str) -> int:
    """获取分表索引（使用确定性哈希，跨进程一致）"""
    return int(hashlib.md5(stock_code.encode()).hexdigest(), 16) % SHARD_COUNT


def get_shard_table(stock_code: str) -> str:
    """获取分表名"""
    return f"kline_daily_{get_shard_index(stock_code):02d}"


def get_all_shard_tables() -> list:
    """获取所有子表名"""
    return [f"kline_daily_{i:02d}" for i in range(SHARD_COUNT)]


def get_shard_tables_for_codes(stock_codes: list) -> dict:
    """获取股票代码列表涉及的子表映射"""
    table_codes = {}
    for code in stock_codes:
        table = get_shard_table(code)
        if table not in table_codes:
            table_codes[table] = []
        table_codes[table].append(code)
    return table_codes
