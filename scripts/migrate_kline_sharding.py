#!/usr/bin/env python3
"""
kline_daily 分表迁移脚本
将旧表数据迁移到新的16张子表中

使用方法：
    python scripts/migrate_kline_sharding.py
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from sqlalchemy import text, func
from app.database import SessionLocal, engine, init_db
from app.models import SHARD_MODELS, get_shard_model


def migrate():
    """执行迁移"""
    db = SessionLocal()

    print("=" * 60)
    print("kline_daily 分表迁移")
    print("=" * 60)
    print()

    # 1. 创建新的子表
    print("[1/4] 创建新的子表...")
    init_db()
    print()

    # 2. 检查旧表是否存在
    print("[2/4] 检查旧表...")
    result = db.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='kline_daily'"))
    old_table_exists = result.fetchone() is not None

    if not old_table_exists:
        print("旧表 kline_daily 不存在，跳过迁移")
        db.close()
        return

    # 统计旧表数据
    count = db.execute(text("SELECT COUNT(*) FROM kline_daily")).scalar()
    print(f"旧表中有 {count} 条记录")
    print()

    # 3. 迁移数据
    print("[3/4] 迁移数据...")
    # 分批读取旧表数据
    batch_size = 10000
    offset = 0
    migrated = 0

    while offset < count:
        # 读取一批数据
        rows = db.execute(text(f"""
            SELECT stock_code, date, open, close, high, low, volume, amount,
                   turnover, pct_change, amplitude
            FROM kline_daily
            LIMIT {batch_size} OFFSET {offset}
        """)).fetchall()

        # 按分表分组
        shard_data = {}
        for row in rows:
            stock_code = row[0]
            model = get_shard_model(stock_code)
            table_name = model.__tablename__

            if table_name not in shard_data:
                shard_data[table_name] = []
            shard_data[table_name].append({
                'stock_code': row[0], 'date': row[1], 'open': row[2],
                'close': row[3], 'high': row[4], 'low': row[5],
                'volume': row[6], 'amount': row[7], 'turnover': row[8],
                'pct_change': row[9], 'amplitude': row[10]
            })

        # 批量写入各子表
        for table_name, data in shard_data.items():
            model = get_shard_model(data[0]['stock_code'])
            db.bulk_insert_mappings(model, data)

        db.commit()
        migrated += len(rows)
        offset += batch_size
        print(f"  已迁移: {migrated}/{count} ({migrated/count*100:.1f}%)")

    print()

    # 4. 验证迁移结果
    print("[4/4] 验证迁移结果...")
    total_new = 0
    for model in SHARD_MODELS:
        count_new = db.execute(text(f"SELECT COUNT(*) FROM {model.__tablename__}")).scalar()
        total_new += count_new

    print(f"  旧表记录数: {count}")
    print(f"  新表记录数: {total_new}")

    if count == total_new:
        print("  验证通过！数据条数一致")
    else:
        print("  警告：数据条数不一致，请检查")

    db.close()

    print()
    print("=" * 60)
    print("迁移完成！")
    print("=" * 60)
    print()
    print("注意：旧表 kline_daily 未删除，确认无问题后可手动删除")


if __name__ == '__main__':
    migrate()
