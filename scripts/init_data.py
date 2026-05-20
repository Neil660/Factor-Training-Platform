#!/usr/bin/env python3
"""
数据初始化脚本
一次性导入近5年全A股数据

使用方法：
    python scripts/init_data.py [--force]

参数：
    --force: 强制重新下载（忽略断点续传）
"""
import sys
import os
import argparse

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.database import init_db
from app.services.data_sync import DataSyncService


def main():
    parser = argparse.ArgumentParser(description='初始化全A股数据')
    parser.add_argument('--force', action='store_true', help='强制重新下载')
    args = parser.parse_args()

    print("=" * 60)
    print("StockSelection 数据初始化")
    print("=" * 60)
    print()

    # 初始化数据库
    print("正在初始化数据库...")
    init_db()
    print()

    # 创建同步服务
    sync_service = DataSyncService()

    # 检查当前状态
    status = sync_service.get_status()
    if status['status'] == 'running':
        print("错误：数据同步正在进行中，请等待完成")
        return

    if status['status'] == 'completed' and not args.force:
        print("数据已初始化完成。如需重新下载，请使用 --force 参数")
        return

    # 开始初始化
    print("开始下载全A股数据...")
    print("预计耗时：2-4小时（5000只股票 × 5年数据）")
    print()

    try:
        sync_service.init_data(force=args.force)
        print()
        print("=" * 60)
        print("数据初始化完成！")
        print("=" * 60)

        # 显示数据概览
        overview = sync_service.get_overview()
        print(f"股票总数: {overview['stock_count']}")
        print(f"K线记录数: {overview['kline_count']}")
        print(f"数据日期范围: {overview['date_range'][0]} ~ {overview['date_range'][1]}")
        print(f"数据库大小: {overview['db_size_mb']} MB")

    except KeyboardInterrupt:
        print()
        print("用户中断，已保存进度。下次运行将自动断点续传。")
    except Exception as e:
        print()
        print(f"初始化失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
