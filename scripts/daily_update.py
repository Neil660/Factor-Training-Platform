#!/usr/bin/env python3
"""
每日增量更新脚本
每个交易日收盘后运行，更新当日数据

使用方法：
    python scripts/daily_update.py

建议：
    - 在Windows任务计划程序中设置每日15:30运行
    - 或在Linux/Mac中使用cron: 30 15 * * 1-5 python /path/to/scripts/daily_update.py
"""
import sys
import os
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.database import init_db
from app.services.data_sync import DataSyncService


def main():
    print("=" * 60)
    print(f"StockSelection 每日增量更新 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    print()

    # 初始化数据库
    init_db()

    # 创建同步服务
    sync_service = DataSyncService()

    # 检查当前状态
    status = sync_service.get_status()
    if status['status'] == 'running':
        print("错误：数据同步正在进行中，请等待完成")
        return

    # 检查是否已初始化
    overview = sync_service.get_overview()
    if overview['stock_count'] == 0:
        print("错误：请先运行 init_data.py 初始化数据")
        return

    # 开始增量更新
    print(f"当前数据状态:")
    print(f"  股票总数: {overview['stock_count']}")
    print(f"  数据日期: {overview['date_range'][0]} ~ {overview['date_range'][1]}")
    print(f"  最后更新: {overview['last_update']}")
    print()

    print("开始增量更新...")
    try:
        sync_service.daily_update()
        print()
        print("增量更新完成！")

        # 显示更新后的数据概览
        overview = sync_service.get_overview()
        print(f"  数据日期: {overview['date_range'][0]} ~ {overview['date_range'][1]}")

    except Exception as e:
        print()
        print(f"增量更新失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
