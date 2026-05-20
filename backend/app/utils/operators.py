"""
因子算子库
实现Alpha101风格的因子计算算子

参考：
- WorldQuant Alpha101
- Qlib
- Alphalens
"""
import pandas as pd
import numpy as np
from typing import Union

# 类型别名
DF = pd.DataFrame
Scalar = Union[int, float]


# ========== 横截面算子 ==========

def rank(x: DF) -> DF:
    """
    截面排名（0~1归一化）
    在每个时间点上，对所有股票的因子值进行排名
    """
    return x.rank(axis=1, pct=True)


def zscore(x: DF) -> DF:
    """
    截面标准化
    在每个时间点上，对所有股票的因子值进行z-score标准化
    """
    mean = x.mean(axis=1)
    std = x.std(axis=1)
    return x.sub(mean, axis=0).div(std, axis=0)


def quantile(x: DF, n: int = 5) -> DF:
    """
    截面分位数分组
    将因子值分为n组，返回组号(1~n)
    """
    return x.apply(lambda row: pd.qcut(row, n, labels=False, duplicates='drop') + 1, axis=1)


# ========== 时序算子 ==========

def delay(x: DF, d: int) -> DF:
    """
    取d天前的值
    delay(close, 1) = 昨收
    """
    return x.shift(d)


def delta(x: DF, d: int) -> DF:
    """
    x - delay(x, d)
    delta(close, 5) = 5日价格变化
    """
    return x - x.shift(d)


def ts_mean(x: DF, d: int) -> DF:
    """
    d日移动平均
    ts_mean(close, 20) = MA20
    """
    return x.rolling(window=d, min_periods=1).mean()


def ts_std(x: DF, d: int) -> DF:
    """
    d日标准差
    """
    return x.rolling(window=d, min_periods=1).std()


def ts_min(x: DF, d: int) -> DF:
    """
    d日最低值
    ts_min(low, 20) = 20日最低价
    """
    return x.rolling(window=d, min_periods=1).min()


def ts_max(x: DF, d: int) -> DF:
    """
    d日最高值
    ts_max(high, 20) = 20日最高价
    """
    return x.rolling(window=d, min_periods=1).max()


def ts_rank(x: DF, d: int) -> DF:
    """
    d日时序排名
    在每个股票的d日窗口内进行排名
    """
    return x.rolling(window=d, min_periods=1).apply(
        lambda s: pd.Series(s).rank(pct=True).iloc[-1], raw=False
    )


def ts_sum(x: DF, d: int) -> DF:
    """
    d日求和
    ts_sum(volume, 5) = 5日成交量之和
    """
    return x.rolling(window=d, min_periods=1).sum()


def ts_corr(x: DF, y: DF, d: int) -> DF:
    """
    d日相关系数
    ts_corr(close, volume, 10) = 10日价量相关系数
    """
    result = pd.DataFrame(index=x.index, columns=x.columns)
    for col in x.columns:
        result[col] = x[col].rolling(window=d, min_periods=1).corr(y[col])
    return result


def ts_cov(x: DF, y: DF, d: int) -> DF:
    """
    d日协方差
    """
    result = pd.DataFrame(index=x.index, columns=x.columns)
    for col in x.columns:
        result[col] = x[col].rolling(window=d, min_periods=1).cov(y[col])
    return result


def decay_linear(x: DF, d: int) -> DF:
    """
    d日线性衰减加权
    权重: [d, d-1, ..., 2, 1] / sum
    """
    weights = np.arange(1, d + 1, dtype=float)
    weights = weights / weights.sum()

    def apply_weights(series):
        if len(series) < d:
            # 不足d天时，使用实际长度的权重
            actual_d = len(series)
            w = np.arange(1, actual_d + 1, dtype=float)
            w = w / w.sum()
            return np.sum(series.values * w)
        return np.sum(series.values[-d:] * weights)

    return x.rolling(window=d, min_periods=1).apply(apply_weights, raw=False)


# ========== 数学运算 ==========

def abs_op(x: DF) -> DF:
    """绝对值"""
    return abs(x)


def log(x: DF) -> DF:
    """自然对数"""
    return np.log(x.clip(lower=1e-10))  # 避免log(0)


def sign(x: DF) -> DF:
    """符号函数: -1, 0, 1"""
    return np.sign(x)


def max_op(x: DF, y: DF) -> DF:
    """取较大值"""
    return pd.DataFrame(
        np.maximum(x.values, y.values),
        index=x.index, columns=x.columns
    )


def min_op(x: DF, y: DF) -> DF:
    """取较小值"""
    return pd.DataFrame(
        np.minimum(x.values, y.values),
        index=x.index, columns=x.columns
    )


def pow_op(x: DF, n: Scalar) -> DF:
    """幂运算"""
    return x ** n


# ========== 条件算子 ==========

def if_else(cond: DF, x: DF, y: DF) -> DF:
    """
    条件选择
    if_else(cond, x, y): cond为真时返回x，否则返回y
    """
    # cond > 0 视为真
    mask = cond > 0
    return pd.DataFrame(
        np.where(mask.values, x.values, y.values),
        index=x.index, columns=x.columns
    )


# ========== 算子注册表 ==========

OPERATORS = {
    # 横截面算子
    'rank': rank,
    'zscore': zscore,
    'quantile': quantile,

    # 时序算子
    'delay': delay,
    'delta': delta,
    'ts_mean': ts_mean,
    'ts_std': ts_std,
    'ts_min': ts_min,
    'ts_max': ts_max,
    'ts_rank': ts_rank,
    'ts_sum': ts_sum,
    'ts_corr': ts_corr,
    'ts_cov': ts_cov,
    'decay_linear': decay_linear,

    # 数学运算
    'abs': abs_op,
    'log': log,
    'sign': sign,
    'max': max_op,
    'min': min_op,
    'pow': pow_op,

    # 条件算子
    'if_else': if_else,
}
