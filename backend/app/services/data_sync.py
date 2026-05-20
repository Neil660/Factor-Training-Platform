"""
数据同步服务
使用AkShare获取K线数据，baostock获取股票列表

功能：
- 一次性导入近5年全A股日线数据
- 每日增量更新
- 断点续传
- 增量去重（支持年份扩展）

性能优化：
- 批量插入替代逐条插入（INSERT OR IGNORE 防重复）
- 批量事务提交
- 批量存在性检查
- 定期清理 Session 缓存防止内存泄漏
"""
import threading
import time
from datetime import datetime, timedelta
from typing import Optional, List
import akshare as ak
import baostock as bs
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import func, exists, text

from app.database import SessionLocal
from app.models import Stock, get_shard_model, SHARD_MODELS, FundamentalDaily, Financial, SyncStatus
from app.config import settings
from app.utils.sharding import get_shard_tables_for_codes


# 批量提交大小
BATCH_COMMIT_SIZE = 50  # 每50只股票提交一次

# 全局锁，防止并发同步
_sync_lock = threading.Lock()


def retry_with_backoff(func, max_retries=3, base_delay=5):
    """带指数退避的重试"""
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            delay = base_delay * (2 ** attempt)
            print(f"请求失败，{delay}秒后重试 ({attempt + 1}/{max_retries}): {str(e)}")
            time.sleep(delay)


class DataSyncService:
    """数据同步服务"""

    def _get_db(self) -> Session:
        """获取新的数据库会话"""
        return SessionLocal()

    def get_status(self) -> dict:
        """获取同步状态"""
        db = self._get_db()
        try:
            status = db.query(SyncStatus).order_by(SyncStatus.id.desc()).first()
            if not status:
                return {
                    "id": 0,
                    "sync_type": "none",
                    "status": "never",
                    "total_stocks": 0,
                    "synced_stocks": 0,
                    "progress": 0
                }

            progress = 0
            if status.total_stocks and status.total_stocks > 0:
                progress = (status.synced_stocks or 0) / status.total_stocks * 100

            return {
                "id": status.id,
                "sync_type": status.sync_type,
                "status": status.status,
                "total_stocks": status.total_stocks,
                "synced_stocks": status.synced_stocks,
                "start_time": status.start_time,
                "end_time": status.end_time,
                "last_stock": status.last_stock,
                "error_message": status.error_message,
                "progress": progress
            }
        finally:
            db.close()

    def get_overview(self) -> dict:
        """获取数据概览"""
        db = self._get_db()
        try:
            stock_count = db.query(func.count(Stock.code)).scalar() or 0

            # 遍历所有子表统计K线数量和日期范围
            kline_count = 0
            min_date = None
            max_date = None
            for model in SHARD_MODELS:
                count = db.query(func.count(model.stock_code)).scalar() or 0
                kline_count += count
                if count > 0:
                    date_range = db.query(
                        func.min(model.date),
                        func.max(model.date)
                    ).first()
                    if date_range[0] and (min_date is None or date_range[0] < min_date):
                        min_date = date_range[0]
                    if date_range[1] and (max_date is None or date_range[1] > max_date):
                        max_date = date_range[1]
            date_range = (min_date or "", max_date or "")

            # 获取数据库大小
            import os
            db_path = settings.DATABASE_URL.replace("sqlite:///", "")
            db_size_mb = os.path.getsize(db_path) / (1024 * 1024) if os.path.exists(db_path) else 0

            # 获取最后更新时间
            last_status = db.query(SyncStatus).filter(
                SyncStatus.status == "completed"
            ).order_by(SyncStatus.end_time.desc()).first()
            last_update = last_status.end_time if last_status else None

            return {
                "stock_count": stock_count,
                "kline_count": kline_count,
                "date_range": date_range,
                "db_size_mb": round(db_size_mb, 2),
                "last_update": last_update
            }
        finally:
            db.close()

    def _get_existing_date_ranges(self, db: Session) -> dict:
        """批量获取每只股票已有数据的日期范围 {stock_code: (min_date, max_date)}"""
        date_ranges = {}
        for model in SHARD_MODELS:
            rows = db.query(
                model.stock_code,
                func.min(model.date),
                func.max(model.date)
            ).group_by(model.stock_code).all()
            for code, min_d, max_d in rows:
                date_ranges[code] = (min_d, max_d)
        return date_ranges

    def _get_existing_dates_for_stock(self, db: Session, stock_code: str, model) -> set:
        """获取某只股票已有的所有日期"""
        rows = db.query(model.date).filter(model.stock_code == stock_code).all()
        return {r[0] for r in rows}

    def _bulk_insert_ignore(self, db: Session, model, records: list):
        """使用 INSERT OR IGNORE 批量插入，自动跳过已存在的记录"""
        if not records:
            return
        table_name = model.__tablename__
        for record in records:
            db.execute(text(f"""
                INSERT OR IGNORE INTO {table_name}
                (stock_code, date, open, close, high, low, volume, amount,
                 turnover, pct_change, amplitude)
                VALUES (:stock_code, :date, :open, :close, :high, :low,
                        :volume, :amount, :turnover, :pct_change, :amplitude)
            """), record)

    def _get_resume_index(self, db: Session, stock_codes: list) -> int:
        """从上一次未完成的同步记录获取断点续传位置"""
        last_running = db.query(SyncStatus).filter(
            SyncStatus.sync_type == "init",
            SyncStatus.status.in_(["running", "failed"]),
            SyncStatus.last_stock.isnot(None)
        ).order_by(SyncStatus.id.desc()).first()

        if last_running and last_running.last_stock in stock_codes:
            return stock_codes.index(last_running.last_stock) + 1
        return 0

    def init_data(self, force: bool = False, years: int = 5):
        """
        初始化数据（全量下载）

        Args:
            force: 是否强制重新下载
            years: 数据年数，可选 1/2/3/5
        """
        if not _sync_lock.acquire(blocking=False):
            print("同步任务正在运行中，跳过本次请求")
            return

        db = self._get_db()
        try:
            # 根据年份计算起始日期
            start_year = datetime.now().year - years
            start_date = f"{start_year}0101"

            # 创建同步记录
            sync_status = SyncStatus(
                sync_type="init",
                status="running",
                start_time=datetime.now()
            )
            db.add(sync_status)
            db.commit()

            try:
                # 1. 获取全部A股代码（使用baostock）
                print("正在获取A股列表...")
                lg = bs.login()
                if lg.error_code != '0':
                    raise Exception(f"baostock登录失败: {lg.error_msg}")

                rs = bs.query_stock_basic()
                stock_list = []
                while (rs.error_code == '0') and rs.next():
                    row = rs.get_row_data()
                    # type=1表示股票，status=1表示上市
                    if row[4] == '1' and row[5] == '1':
                        stock_list.append({
                            'code': row[0].replace('sh.', '').replace('sz.', ''),
                            'name': row[1],
                            'market': 'SH' if row[0].startswith('sh') else 'SZ'
                        })
                bs.logout()

                total_stocks = len(stock_list)
                sync_status.total_stocks = total_stocks
                db.commit()

                # 2. 写入stocks表
                for item in stock_list:
                    code = item['code']
                    name = item['name']
                    market = item['market']

                    existing = db.query(Stock).filter(Stock.code == code).first()
                    if existing:
                        existing.name = name
                        existing.updated_at = datetime.now()
                    else:
                        stock = Stock(code=code, name=name, market=market)
                        db.add(stock)

                db.commit()
                db.expire_all()  # 清理缓存释放内存
                print(f"股票列表更新完成，共{total_stocks}只")

                # 3. 批量获取已有数据的日期范围（非强制模式）
                existing_date_ranges = {}
                if not force:
                    print("正在检查已有数据...")
                    existing_date_ranges = self._get_existing_date_ranges(db)
                    print(f"已有 {len(existing_date_ranges)} 只股票数据")

                # 4. 获取断点续传位置（从历史同步记录查询）
                stock_codes = [s['code'] for s in stock_list]
                start_index = 0
                if not force:
                    start_index = self._get_resume_index(db, stock_codes)
                    if start_index > 0:
                        print(f"从第 {start_index + 1} 只股票断点续传")

                # 5. 遍历下载K线数据
                end_date = datetime.now().strftime('%Y%m%d')
                start_date_dt = datetime.strptime(start_date, '%Y%m%d').strftime('%Y-%m-%d')
                batch_count = 0  # 批量提交计数器

                for i in range(start_index, total_stocks):
                    code = stock_list[i]['code']
                    name = stock_list[i]['name']

                    try:
                        # 智能增量判断：检查是否需要下载数据
                        need_download = True
                        actual_start_date = start_date

                        if not force and code in existing_date_ranges:
                            existing_min, existing_max = existing_date_ranges[code]
                            # 已有数据覆盖了请求的完整范围，跳过
                            if existing_min <= start_date_dt and existing_max >= datetime.now().strftime('%Y-%m-%d'):
                                need_download = False
                            else:
                                # 需要补充数据：取已有数据之后的日期作为起点
                                # 如果已有数据的最早日期晚于请求的起始日期，需要下载完整范围
                                if existing_min > start_date_dt:
                                    actual_start_date = start_date  # 需要补充更早的数据
                                else:
                                    # 只需要补充最新数据
                                    next_day = (datetime.strptime(existing_max, '%Y-%m-%d') + timedelta(days=1)).strftime('%Y%m%d')
                                    if next_day >= end_date:
                                        need_download = False
                                    else:
                                        actual_start_date = next_day

                        if not need_download:
                            continue

                        # 下载K线数据（带重试）
                        df = retry_with_backoff(
                            lambda: ak.stock_zh_a_hist(
                                symbol=code,
                                period='daily',
                                start_date=actual_start_date,
                                end_date=end_date,
                                adjust='qfq'
                            ),
                            max_retries=3,
                            base_delay=3
                        )

                        if df is not None and len(df) > 0:
                            # 获取对应的分表模型
                            KlineModel = get_shard_model(code)

                            # 构建记录列表
                            records = []
                            for _, row in df.iterrows():
                                records.append({
                                    'stock_code': code,
                                    'date': row['日期'],
                                    'open': float(row['开盘']),
                                    'close': float(row['收盘']),
                                    'high': float(row['最高']),
                                    'low': float(row['最低']),
                                    'volume': float(row['成交量']),
                                    'amount': float(row['成交额']),
                                    'turnover': float(row['换手率']) if '换手率' in row else None,
                                    'pct_change': float(row['涨跌幅']) if '涨跌幅' in row else None,
                                    'amplitude': float(row['振幅']) if '振幅' in row else None,
                                })

                            # 使用 INSERT OR IGNORE 批量插入，自动跳过已存在记录
                            self._bulk_insert_ignore(db, KlineModel, records)

                        # 更新进度
                        sync_status.synced_stocks = i + 1
                        sync_status.last_stock = code
                        batch_count += 1

                        # 批量提交（每 BATCH_COMMIT_SIZE 只股票提交一次）
                        if batch_count >= BATCH_COMMIT_SIZE:
                            db.commit()
                            db.expire_all()  # 清理 Identity Map 防止内存泄漏
                            batch_count = 0

                        if (i + 1) % 100 == 0:
                            print(f"进度: {i + 1}/{total_stocks} ({(i + 1) / total_stocks * 100:.1f}%)")

                        # 控制请求频率
                        time.sleep(settings.SYNC_REQUEST_INTERVAL)

                    except Exception as e:
                        print(f"下载{code} {name}失败: {str(e)}")
                        continue

                # 6. 提交剩余数据
                db.commit()

                # 7. 完成
                sync_status.status = "completed"
                sync_status.end_time = datetime.now()
                sync_status.synced_stocks = total_stocks
                db.commit()
                print("数据初始化完成")

            except Exception as e:
                db.rollback()
                sync_status.status = "failed"
                sync_status.error_message = str(e)
                sync_status.end_time = datetime.now()
                db.commit()
                print(f"数据初始化失败: {str(e)}")
        finally:
            db.close()
            _sync_lock.release()

    def daily_update(self):
        """
        每日增量更新
        """
        if not _sync_lock.acquire(blocking=False):
            print("同步任务正在运行中，跳过本次请求")
            return

        db = self._get_db()
        try:
            # 创建同步记录
            sync_status = SyncStatus(
                sync_type="daily",
                status="running",
                start_time=datetime.now()
            )
            db.add(sync_status)
            db.commit()

            try:
                # 获取所有股票
                stocks = db.query(Stock).all()
                total_stocks = len(stocks)
                sync_status.total_stocks = total_stocks
                db.commit()

                updated_count = 0
                today = datetime.now().strftime('%Y%m%d')
                batch_count = 0

                for i, stock in enumerate(stocks):
                    try:
                        # 获取对应的分表模型
                        KlineModel = get_shard_model(stock.code)

                        # 获取最新日期
                        latest = db.query(func.max(KlineModel.date)).filter(
                            KlineModel.stock_code == stock.code
                        ).scalar()

                        if latest:
                            # 从最新日期的下一天开始
                            start_date = (datetime.strptime(latest, '%Y-%m-%d') + timedelta(days=1)).strftime('%Y%m%d')
                        else:
                            # 没有数据，从配置的起始日期开始
                            start_date = settings.SYNC_START_DATE

                        if start_date >= today:
                            continue

                        # 下载增量数据（带重试）
                        _start_date = start_date
                        _stock_code = stock.code
                        df = retry_with_backoff(
                            lambda: ak.stock_zh_a_hist(
                                symbol=_stock_code,
                                period='daily',
                                start_date=_start_date,
                                end_date=today,
                                adjust='qfq'
                            ),
                            max_retries=3,
                            base_delay=3
                        )

                        if df is not None and len(df) > 0:
                            # 构建记录列表
                            records = []
                            for _, row in df.iterrows():
                                records.append({
                                    'stock_code': stock.code,
                                    'date': row['日期'],
                                    'open': float(row['开盘']),
                                    'close': float(row['收盘']),
                                    'high': float(row['最高']),
                                    'low': float(row['最低']),
                                    'volume': float(row['成交量']),
                                    'amount': float(row['成交额']),
                                    'turnover': float(row['换手率']) if '换手率' in row else None,
                                    'pct_change': float(row['涨跌幅']) if '涨跌幅' in row else None,
                                    'amplitude': float(row['振幅']) if '振幅' in row else None,
                                })
                            # 使用 INSERT OR IGNORE 防止重复
                            self._bulk_insert_ignore(db, KlineModel, records)
                            updated_count += 1

                        # 更新进度
                        sync_status.synced_stocks = i + 1
                        batch_count += 1

                        # 批量提交
                        if batch_count >= BATCH_COMMIT_SIZE:
                            db.commit()
                            db.expire_all()  # 清理缓存释放内存
                            batch_count = 0

                        if (i + 1) % 100 == 0:
                            print(f"增量更新进度: {i + 1}/{total_stocks}")

                        # 控制请求频率
                        time.sleep(settings.SYNC_REQUEST_INTERVAL)

                    except Exception as e:
                        print(f"更新{stock.code}失败: {str(e)}")
                        continue

                # 提交剩余数据
                db.commit()

                # 完成
                sync_status.status = "completed"
                sync_status.end_time = datetime.now()
                db.commit()
                print(f"增量更新完成，更新{updated_count}只股票")

            except Exception as e:
                db.rollback()
                sync_status.status = "failed"
                sync_status.error_message = str(e)
                sync_status.end_time = datetime.now()
                db.commit()
                print(f"增量更新失败: {str(e)}")
        finally:
            db.close()
            _sync_lock.release()
