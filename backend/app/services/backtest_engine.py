"""
模拟交易回测引擎

功能：
- 基于因子值选股（Top N）
- A股交易规则处理
- 交易成本计算
- 收益曲线生成

参考：
- Backtrader
- Rqalpha
"""
import json
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Backtest, Trade, DailySnapshot, SHARD_MODELS, get_shard_model, Stock
from app.utils.sharding import get_shard_tables_for_codes
from app.services.factor_engine import FactorEngine
from app.utils.a_stock_rules import (
    get_limit_rate, is_limit_up, is_limit_down, is_one_word_limit_up,
    is_trading_day, calc_lot_size, calc_commission, calc_stamp_tax, calc_slippage
)
from app.config import settings


class BacktestEngine:
    """回测引擎"""

    def __init__(self):
        self.db = SessionLocal()
        self.engine = FactorEngine()

    def run_backtest(self, backtest_id: int, config: dict):
        """
        执行回测

        Args:
            backtest_id: 回测ID
            config: 回测配置
        """
        # 获取回测记录
        backtest = self.db.query(Backtest).filter(Backtest.id == backtest_id).first()
        if not backtest:
            raise ValueError(f"回测不存在: {backtest_id}")

        # 更新状态为运行中
        backtest.status = "running"
        backtest.progress = 0
        self.db.commit()

        try:
            factor_id = config.get("factor_id")
            stock_pool = config.get("stock_pool", "all_a")
            start_date = config.get("start_date")
            end_date = config.get("end_date")
            initial_capital = config.get("initial_capital", settings.DEFAULT_INITIAL_CAPITAL)
            rebalance_freq = config.get("rebalance_freq", "monthly")
            select_method = config.get("select_method", "top_n")
            top_n = config.get("top_n", 10)
            trade_rules = config.get("trade_rules", {})

            # 获取因子配置
            from app.models import Factor
            factor = self.db.query(Factor).filter(Factor.id == factor_id).first()
            if not factor:
                raise ValueError(f"因子不存在: {factor_id}")

            # 计算因子值
            factor_values = self.engine.calculate_factor(
                formula=factor.formula,
                stock_pool=stock_pool,
                start_date=start_date,
                end_date=end_date
            )

            # 获取K线数据
            kline_data = self._load_kline_data(stock_pool, start_date, end_date)

            # 执行模拟交易
            result = self._simulate_trading(
                backtest_id=backtest_id,
                factor_values=factor_values,
                kline_data=kline_data,
                initial_capital=initial_capital,
                rebalance_freq=rebalance_freq,
                select_method=select_method,
                top_n=top_n,
                trade_rules=trade_rules
            )

            # 更新回测记录
            backtest.status = "completed"
            backtest.progress = 100
            backtest.result = json.dumps(result)
            self.db.commit()

        except Exception as e:
            backtest.status = "failed"
            backtest.result = json.dumps({"error": str(e)})
            self.db.commit()
            raise

    def _load_kline_data(
        self,
        stock_pool: str,
        start_date: str,
        end_date: str
    ) -> Dict[str, pd.DataFrame]:
        """加载K线数据"""
        # 获取股票池
        if stock_pool == "all_a":
            stocks = self.db.query(Stock.code).filter(Stock.is_st == 0).all()
        else:
            stocks = self.db.query(Stock.code).filter(Stock.is_st == 0).limit(500).all()

        stock_codes = [s.code for s in stocks]

        # 按分表查询K线数据
        table_codes_map = get_shard_tables_for_codes(stock_codes)
        klines = []
        for table_name, codes in table_codes_map.items():
            model = None
            for m in SHARD_MODELS:
                if m.__tablename__ == table_name:
                    model = m
                    break
            if model is None:
                continue
            query = self.db.query(model).filter(
                model.stock_code.in_(codes),
                model.date >= start_date,
                model.date <= end_date
            )
            klines.extend(query.all())

        # 转换为DataFrame
        records = []
        for k in klines:
            records.append({
                'date': k.date,
                'stock_code': k.stock_code,
                'open': k.open,
                'close': k.close,
                'high': k.high,
                'low': k.low,
                'volume': k.volume,
            })

        df = pd.DataFrame(records)
        if df.empty:
            raise ValueError("没有K线数据")

        # 转换为pivot格式
        data = {}
        for field in ['open', 'close', 'high', 'low', 'volume']:
            pivot = df.pivot(index='date', columns='stock_code', values=field)
            pivot = pivot.sort_index()
            data[field] = pivot

        return data

    def _simulate_trading(
        self,
        backtest_id: int,
        factor_values: pd.DataFrame,
        kline_data: Dict[str, pd.DataFrame],
        initial_capital: float,
        rebalance_freq: str,
        select_method: str,
        top_n: int,
        trade_rules: dict
    ) -> dict:
        """
        模拟交易

        Args:
            backtest_id: 回测ID
            factor_values: 因子值
            kline_data: K线数据
            initial_capital: 初始资金
            rebalance_freq: 调仓频率
            select_method: 选股方法
            top_n: 选股数量
            trade_rules: 交易规则

        Returns:
            回测结果
        """
        # 交易规则参数
        commission_rate = trade_rules.get("commission_rate", settings.DEFAULT_COMMISSION_RATE)
        slippage_rate = trade_rules.get("slippage", settings.DEFAULT_SLIPPAGE)
        stamp_tax_rate = trade_rules.get("stamp_tax_rate", settings.DEFAULT_STAMP_TAX_RATE)
        max_positions = trade_rules.get("max_positions", top_n)

        # 获取日期序列
        dates = factor_values.index.tolist()
        close_prices = kline_data['close']
        open_prices = kline_data['open']
        volumes = kline_data['volume']

        # 初始化状态
        cash = initial_capital
        positions = {}  # {stock_code: {'quantity': ..., 'cost': ...}}
        trades = []
        snapshots = []
        peak_assets = initial_capital
        max_drawdown = 0

        # 确定调仓日
        rebalance_dates = self._get_rebalance_dates(dates, rebalance_freq)

        # 逐日模拟
        for i, date in enumerate(dates):
            # 获取当日价格
            if date not in close_prices.index:
                continue

            today_close = close_prices.loc[date]
            today_open = open_prices.loc[date] if date in open_prices.index else today_close
            today_volume = volumes.loc[date] if date in volumes.index else pd.Series(0)

            # 计算当日持仓市值
            market_value = 0
            for stock_code, pos in positions.items():
                if stock_code in today_close.index:
                    price = today_close[stock_code]
                    if not np.isnan(price):
                        market_value += price * pos['quantity']

            total_assets = cash + market_value

            # 记录快照
            daily_return = 0
            if snapshots:
                prev_assets = snapshots[-1]['total_assets']
                if prev_assets > 0:
                    daily_return = (total_assets - prev_assets) / prev_assets

            cum_return = (total_assets - initial_capital) / initial_capital

            snapshots.append({
                "backtest_id": backtest_id,
                "date": date,
                "cash": cash,
                "market_value": market_value,
                "total_assets": total_assets,
                "daily_return": daily_return,
                "cum_return": cum_return,
                "benchmark_return": 0
            })

            # 更新最大回撤
            peak_assets = max(peak_assets, total_assets)
            drawdown = (peak_assets - total_assets) / peak_assets if peak_assets > 0 else 0
            max_drawdown = max(max_drawdown, drawdown)

            # 调仓日处理
            if date in rebalance_dates:
                # 1. 获取当日因子值
                if date not in factor_values.index:
                    continue

                fv = factor_values.loc[date].dropna()

                # 2. 排除停牌和涨跌停股票
                valid_stocks = []
                for stock_code in fv.index:
                    if stock_code not in today_close.index:
                        continue
                    price = today_close[stock_code]
                    volume = today_volume.get(stock_code, 0) if stock_code in today_volume.index else 0

                    if np.isnan(price) or price <= 0:
                        continue
                    if not is_trading_day(volume):
                        continue

                    valid_stocks.append(stock_code)

                if not valid_stocks:
                    continue

                # 3. 按因子值排序选股
                fv_valid = fv[valid_stocks]
                if select_method == "top_n":
                    selected = fv_valid.nlargest(top_n).index.tolist()
                else:
                    selected = fv_valid.nsmallest(top_n).index.tolist()

                # 4. 卖出不在新名单中的持仓
                stocks_to_sell = [s for s in positions.keys() if s not in selected]
                for stock_code in stocks_to_sell:
                    if stock_code not in today_close.index:
                        continue

                    price = today_close[stock_code]
                    if np.isnan(price):
                        continue

                    # 检查是否跌停无法卖出
                    prev_price = close_prices.loc[dates[i - 1]].get(stock_code, 0) if i > 0 else 0
                    if is_limit_down(price, prev_price, stock_code):
                        continue

                    pos = positions[stock_code]
                    quantity = pos['quantity']

                    # 计算卖出成本
                    actual_price, slippage_cost = calc_slippage(price, slippage_rate, "SELL")
                    amount = actual_price * quantity
                    commission = calc_commission(amount, commission_rate)
                    stamp_tax = calc_stamp_tax(amount, stamp_tax_rate, "SELL")

                    net_amount = amount - commission - stamp_tax - slippage_cost
                    pnl = net_amount - pos['cost']
                    pnl_rate = pnl / pos['cost'] if pos['cost'] > 0 else 0

                    cash += net_amount

                    # 记录交易
                    trade = Trade(
                        backtest_id=backtest_id,
                        stock_code=stock_code,
                        stock_name=stock_code,
                        trade_date=date,
                        direction="SELL",
                        price=price,
                        quantity=quantity,
                        amount=amount,
                        commission=commission,
                        slippage_cost=slippage_cost,
                        stamp_tax=stamp_tax,
                        pnl=pnl,
                        pnl_rate=pnl_rate,
                        reason="调仓卖出"
                    )
                    self.db.add(trade)
                    trades.append(trade)

                    del positions[stock_code]

                # 5. 买入新股票
                stocks_to_buy = [s for s in selected if s not in positions]
                if stocks_to_buy:
                    # 计算每只股票的分配金额
                    alloc_amount = cash / len(stocks_to_buy)

                    for stock_code in stocks_to_buy:
                        if stock_code not in today_open.index:
                            continue

                        price = today_open[stock_code]
                        if np.isnan(price) or price <= 0:
                            continue

                        # 检查是否涨停无法买入
                        prev_price = close_prices.loc[dates[i - 1]].get(stock_code, 0) if i > 0 else 0
                        if is_one_word_limit_up(price, price, price, price, prev_price, stock_code):
                            continue

                        # 计算买入数量（按手取整）
                        actual_price, slippage_cost = calc_slippage(price, slippage_rate, "BUY")
                        quantity = calc_lot_size(int(alloc_amount / actual_price))

                        if quantity <= 0:
                            continue

                        # 计算买入成本
                        amount = actual_price * quantity
                        commission = calc_commission(amount, commission_rate)
                        total_cost = amount + commission + slippage_cost

                        if total_cost > cash:
                            continue

                        cash -= total_cost

                        positions[stock_code] = {
                            'quantity': quantity,
                            'cost': total_cost,
                            'buy_date': date,
                            'buy_price': price
                        }

                        # 记录交易
                        trade = Trade(
                            backtest_id=backtest_id,
                            stock_code=stock_code,
                            stock_name=stock_code,
                            trade_date=date,
                            direction="BUY",
                            price=price,
                            quantity=quantity,
                            amount=amount,
                            commission=commission,
                            slippage_cost=slippage_cost,
                            stamp_tax=0,
                            reason="调仓买入"
                        )
                        self.db.add(trade)
                        trades.append(trade)

            # 更新进度
            progress = (i + 1) / len(dates) * 100
            if progress % 10 < 1:
                backtest.progress = progress
                self.db.commit()

        # 保存快照
        for snapshot in snapshots:
            snap = DailySnapshot(**snapshot)
            self.db.add(snap)
        self.db.commit()

        # 计算汇总指标
        result = self._calc_metrics(
            snapshots=snapshots,
            trades=trades,
            initial_capital=initial_capital,
            max_drawdown=max_drawdown
        )

        return result

    def _get_rebalance_dates(self, dates: List[str], freq: str) -> List[str]:
        """
        获取调仓日期

        Args:
            dates: 所有日期
            freq: 调仓频率

        Returns:
            调仓日期列表
        """
        if freq == "daily":
            return dates
        elif freq == "weekly":
            # 每周一调仓
            return [d for d in dates if pd.Timestamp(d).weekday() == 0]
        elif freq == "monthly":
            # 每月第一个交易日调仓
            monthly_dates = []
            current_month = None
            for d in dates:
                month = pd.Timestamp(d).month
                if month != current_month:
                    monthly_dates.append(d)
                    current_month = month
            return monthly_dates
        else:
            return dates

    def _calc_metrics(
        self,
        snapshots: List[dict],
        trades: List[Trade],
        initial_capital: float,
        max_drawdown: float
    ) -> dict:
        """
        计算回测指标

        Args:
            snapshots: 每日快照
            trades: 交易记录
            initial_capital: 初始资金
            max_drawdown: 最大回撤

        Returns:
            回测指标
        """
        if not snapshots:
            return {}

        # 基本指标
        final_assets = snapshots[-1]['total_assets']
        total_return = (final_assets - initial_capital) / initial_capital
        days = len(snapshots)
        annual_return = (1 + total_return) ** (252 / days) - 1 if days > 0 else 0

        # 日收益率序列
        daily_returns = [s['daily_return'] for s in snapshots]
        avg_daily_return = np.mean(daily_returns)
        std_daily_return = np.std(daily_returns)

        # 夏普比率
        risk_free_rate = settings.RISK_FREE_RATE
        sharpe_ratio = (annual_return - risk_free_rate) / (std_daily_return * np.sqrt(252)) if std_daily_return > 0 else 0

        # Calmar比率
        calmar_ratio = annual_return / max_drawdown if max_drawdown > 0 else 0

        # Sortino比率
        down_returns = [r for r in daily_returns if r < 0]
        down_dev = np.std(down_returns) if down_returns else 0
        sortino_ratio = (annual_return - risk_free_rate) / (down_dev * np.sqrt(252)) if down_dev > 0 else 0

        # 交易统计
        sell_trades = [t for t in trades if t.direction == "SELL"]
        win_trades = [t for t in sell_trades if t.pnl and t.pnl > 0]
        lose_trades = [t for t in sell_trades if t.pnl and t.pnl <= 0]

        win_rate = len(win_trades) / len(sell_trades) if sell_trades else 0
        avg_win = np.mean([t.pnl for t in win_trades]) if win_trades else 0
        avg_lose = np.mean([abs(t.pnl) for t in lose_trades]) if lose_trades else 0
        profit_loss_ratio = avg_win / avg_lose if avg_lose > 0 else 0

        # 交易成本
        total_commission = sum(t.commission for t in trades)
        total_slippage = sum(t.slippage_cost for t in trades)
        total_stamp_tax = sum(t.stamp_tax for t in trades)

        return {
            "total_return": total_return,
            "annual_return": annual_return,
            "max_drawdown": max_drawdown,
            "sharpe_ratio": sharpe_ratio,
            "calmar_ratio": calmar_ratio,
            "sortino_ratio": sortino_ratio,
            "win_rate": win_rate,
            "profit_loss_ratio": profit_loss_ratio,
            "trade_count": len(sell_trades),
            "total_commission": total_commission,
            "total_slippage": total_slippage,
            "total_stamp_tax": total_stamp_tax
        }
