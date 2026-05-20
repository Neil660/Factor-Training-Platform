"""
A股交易规则
实现A股市场的特殊交易规则

参考：
- Rqalpha
- Backtrader
"""
from typing import Tuple


def get_limit_rate(stock_code: str) -> float:
    """
    获取涨跌停幅度

    Args:
        stock_code: 股票代码

    Returns:
        涨跌停幅度 (如0.10表示10%)

    规则：
    - 主板(60/00开头): 10%
    - 创业板(300/301开头): 20%
    - 科创板(688开头): 20%
    - 北交所(8开头): 30%
    - ST股: 5%
    """
    code = stock_code.strip()

    # 创业板和科创板: 20%
    if code.startswith(('300', '301', '688')):
        return 0.20

    # 北交所: 30%
    if code.startswith('8'):
        return 0.30

    # 主板: 10%
    return 0.10


def is_limit_up(close: float, prev_close: float, stock_code: str) -> bool:
    """
    判断是否涨停

    Args:
        close: 当前收盘价
        prev_close: 前一日收盘价
        stock_code: 股票代码

    Returns:
        是否涨停
    """
    if prev_close <= 0:
        return False
    change_pct = (close - prev_close) / prev_close
    limit_rate = get_limit_rate(stock_code)
    return change_pct >= limit_rate - 0.001  # 允许0.1%误差


def is_limit_down(close: float, prev_close: float, stock_code: str) -> bool:
    """
    判断是否跌停

    Args:
        close: 当前收盘价
        prev_close: 前一日收盘价
        stock_code: 股票代码

    Returns:
        是否跌停
    """
    if prev_close <= 0:
        return False
    change_pct = (close - prev_close) / prev_close
    limit_rate = get_limit_rate(stock_code)
    return change_pct <= -limit_rate + 0.001  # 允许0.1%误差


def is_one_word_limit_up(open_price: float, close: float, high: float, low: float,
                         prev_close: float, stock_code: str) -> bool:
    """
    判断是否一字涨停（开盘即涨停，无法买入）

    Args:
        open_price: 开盘价
        close: 收盘价
        high: 最高价
        low: 最低价
        prev_close: 前一日收盘价
        stock_code: 股票代码

    Returns:
        是否一字涨停
    """
    if prev_close <= 0:
        return False
    limit_rate = get_limit_rate(stock_code)
    limit_price = prev_close * (1 + limit_rate)

    # 一字涨停：开盘=收盘=最高=最低=涨停价
    return (abs(open_price - limit_price) / limit_price < 0.001 and
            abs(close - limit_price) / limit_price < 0.001 and
            abs(high - limit_price) / limit_price < 0.001 and
            abs(low - limit_price) / limit_price < 0.001)


def is_trading_day(volume: float) -> bool:
    """
    判断是否为交易日（非停牌）

    Args:
        volume: 成交量

    Returns:
        是否为交易日
    """
    return volume > 0


def calc_lot_size(quantity: int) -> int:
    """
    按手数取整（A股1手=100股）

    Args:
        quantity: 股票数量

    Returns:
        取整后的数量
    """
    return (quantity // 100) * 100


def calc_commission(amount: float, commission_rate: float = 0.0003,
                    min_commission: float = 5.0) -> float:
    """
    计算佣金

    Args:
        amount: 成交金额
        commission_rate: 佣金费率 (默认万三)
        min_commission: 最低佣金 (默认5元)

    Returns:
        佣金金额
    """
    commission = amount * commission_rate
    return max(commission, min_commission)


def calc_stamp_tax(amount: float, stamp_tax_rate: float = 0.0005,
                   direction: str = "SELL") -> float:
    """
    计算印花税（仅卖出时收取）

    Args:
        amount: 成交金额
        stamp_tax_rate: 印花税率 (默认万五)
        direction: 交易方向 BUY/SELL

    Returns:
        印花税金额
    """
    if direction == "SELL":
        return amount * stamp_tax_rate
    return 0


def calc_slippage(price: float, slippage_rate: float = 0.001,
                  direction: str = "BUY") -> Tuple[float, float]:
    """
    计算滑点后的实际成交价

    Args:
        price: 理论成交价
        slippage_rate: 滑点比例 (默认0.1%)
        direction: 交易方向 BUY/SELL

    Returns:
        (实际成交价, 滑点成本)
    """
    if direction == "BUY":
        actual_price = price * (1 + slippage_rate)
    else:
        actual_price = price * (1 - slippage_rate)

    slippage_cost = abs(actual_price - price)
    return actual_price, slippage_cost


def get_market(code: str) -> str:
    """
    获取股票市场

    Args:
        code: 股票代码

    Returns:
        市场代码 SH/SZ/BJ
    """
    code = code.strip()
    if code.startswith('6'):
        return 'SH'
    elif code.startswith(('0', '3')):
        return 'SZ'
    elif code.startswith('8'):
        return 'BJ'
    return 'SZ'


def is_st(stock_name: str) -> bool:
    """
    判断是否为ST股

    Args:
        stock_name: 股票名称

    Returns:
        是否为ST股
    """
    return 'ST' in stock_name.upper() or '*ST' in stock_name.upper()
