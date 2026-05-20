"""
因子有效性分析服务

核心指标：
- IC (Information Coefficient): 因子值与未来收益的秩相关系数
- IR (Information Ratio): IC的均值/IC的标准差
- 分层回测: 按因子值分组回测，验证因子单调性
- 样本内外对比: 检测过拟合

参考：
- WorldQuant Alpha101
- Qlib
- Alphalens
"""
import json
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
from scipy.stats import spearmanr
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Factor, FactorAnalysis
from app.services.factor_engine import FactorEngine
from app.config import settings


class FactorAnalysisService:
    """因子分析服务"""

    def __init__(self):
        self.db = SessionLocal()
        self.engine = FactorEngine()

    def run_analysis(
        self,
        factor_id: int,
        start_date: str,
        end_date: str,
        stock_pool: str = "all_a",
        n_quantiles: int = 5,
        rebalance_freq: str = "monthly"
    ):
        """
        执行因子验证

        Args:
            factor_id: 因子ID
            start_date: 开始日期
            end_date: 结束日期
            stock_pool: 股票池
            n_quantiles: 分组数量
            rebalance_freq: 调仓频率
        """
        # 获取因子配置
        factor = self.db.query(Factor).filter(Factor.id == factor_id).first()
        if not factor:
            raise ValueError(f"因子不存在: {factor_id}")

        try:
            # 1. 计算因子值
            factor_values = self.engine.calculate_factor(
                formula=factor.formula,
                stock_pool=stock_pool,
                start_date=start_date,
                end_date=end_date
            )

            # 2. 计算未来收益率
            future_returns = self._calc_future_returns(factor_values, rebalance_freq)

            # 3. 计算IC
            ic_series = self._calc_ic_series(factor_values, future_returns)
            ic_mean = np.mean([x['ic'] for x in ic_series])
            ic_std = np.std([x['ic'] for x in ic_series])
            ir = ic_mean / ic_std if ic_std > 0 else 0
            ic_positive_rate = sum(1 for x in ic_series if x['ic'] > 0) / len(ic_series) if ic_series else 0

            # 4. 分层回测
            quantile_returns = self._calc_quantile_returns(
                factor_values, future_returns, n_quantiles
            )

            # 5. 计算多空收益
            long_short_annual = self._calc_long_short_return(quantile_returns)

            # 6. 单调性检验
            monotonicity = self._check_monotonicity(quantile_returns)

            # 7. 因子换手率
            turnover_rate = self._calc_turnover_rate(factor_values, n_quantiles)

            # 8. 样本内外对比
            in_out_sample = self._calc_in_out_sample(
                factor_values, future_returns, start_date, end_date
            )

            # 9. 综合评级
            rating = self._calc_rating(
                ic_mean, ir, ic_positive_rate, long_short_annual, monotonicity
            )

            # 10. 保存结果
            result = {
                "factor_id": factor_id,
                "factor_name": factor.name,
                "ic_mean": ic_mean,
                "ic_std": ic_std,
                "ir": ir,
                "ic_positive_rate": ic_positive_rate,
                "long_short_annual": long_short_annual,
                "quantile_returns": quantile_returns,
                "monotonicity": monotonicity,
                "turnover_rate": turnover_rate,
                "in_out_sample": in_out_sample,
                "rating": rating,
                "ic_series": ic_series,
                "status": "completed"
            }

            # 更新因子记录
            factor.validation_result = json.dumps(result)
            factor.status = "validated"
            self.db.commit()

            # 保存详细分析数据
            self._save_analysis_data(factor_id, "ic_series", ic_series)
            self._save_analysis_data(factor_id, "quantile_returns", quantile_returns)

        except Exception as e:
            factor.validation_result = json.dumps({"status": "failed", "error": str(e)})
            self.db.commit()
            raise

    def _calc_future_returns(
        self,
        factor_values: pd.DataFrame,
        rebalance_freq: str
    ) -> pd.DataFrame:
        """
        计算未来收益率

        Args:
            factor_values: 因子值DataFrame
            rebalance_freq: 调仓频率

        Returns:
            未来收益率DataFrame
        """
        # 根据调仓频率计算未来收益
        if rebalance_freq == "daily":
            future_returns = factor_values.shift(-1) / factor_values - 1
        elif rebalance_freq == "weekly":
            future_returns = factor_values.shift(-5) / factor_values - 1
        elif rebalance_freq == "monthly":
            future_returns = factor_values.shift(-20) / factor_values - 1
        else:
            future_returns = factor_values.shift(-20) / factor_values - 1

        return future_returns

    def _calc_ic_series(
        self,
        factor_values: pd.DataFrame,
        future_returns: pd.DataFrame
    ) -> List[dict]:
        """
        计算IC时序

        Args:
            factor_values: 因子值
            future_returns: 未来收益率

        Returns:
            IC时序列表 [{'date': '...', 'ic': 0.05}, ...]
        """
        ic_series = []
        dates = factor_values.index.tolist()

        for date in dates:
            fv = factor_values.loc[date].dropna()
            fr = future_returns.loc[date].dropna()

            # 取交集
            common = fv.index.intersection(fr.index)
            if len(common) < 10:
                continue

            fv_common = fv[common]
            fr_common = fr[common]

            # 计算Spearman秩相关系数
            ic, _ = spearmanr(fv_common.values, fr_common.values)
            if not np.isnan(ic):
                ic_series.append({"date": date, "ic": ic})

        return ic_series

    def _calc_quantile_returns(
        self,
        factor_values: pd.DataFrame,
        future_returns: pd.DataFrame,
        n_quantiles: int
    ) -> List[dict]:
        """
        计算分层收益

        Args:
            factor_values: 因子值
            future_returns: 未来收益率
            n_quantiles: 分组数量

        Returns:
            分层收益列表 [{'group': 1, 'annual_return': 0.05, 'cum_return': 0.25}, ...]
        """
        # 计算每个分组的平均收益
        group_returns = {g: [] for g in range(1, n_quantiles + 1)}
        dates = factor_values.index.tolist()

        for date in dates:
            fv = factor_values.loc[date].dropna()
            fr = future_returns.loc[date].dropna()

            common = fv.index.intersection(fr.index)
            if len(common) < n_quantiles * 10:
                continue

            fv_common = fv[common]
            fr_common = fr[common]

            # 按因子值分组
            try:
                groups = pd.qcut(fv_common, n_quantiles, labels=False, duplicates='drop') + 1
            except:
                continue

            # 计算每组平均收益
            for g in range(1, n_quantiles + 1):
                mask = groups == g
                if mask.sum() > 0:
                    avg_return = fr_common[mask].mean()
                    group_returns[g].append(avg_return)

        # 计算年化收益和累计收益
        result = []
        for g in range(1, n_quantiles + 1):
            returns = group_returns[g]
            if not returns:
                result.append({"group": g, "annual_return": 0, "cum_return": 0})
                continue

            # 年化收益（假设月频调仓）
            annual_return = np.mean(returns) * 12
            # 累计收益
            cum_return = np.prod([1 + r for r in returns]) - 1

            result.append({
                "group": g,
                "annual_return": annual_return,
                "cum_return": cum_return
            })

        return result

    def _calc_long_short_return(self, quantile_returns: List[dict]) -> float:
        """
        计算多空年化收益

        Args:
            quantile_returns: 分层收益

        Returns:
            多空年化收益
        """
        if len(quantile_returns) < 2:
            return 0

        # 做多最高组，做空最低组
        high_return = quantile_returns[-1]["annual_return"]
        low_return = quantile_returns[0]["annual_return"]

        return high_return - low_return

    def _check_monotonicity(self, quantile_returns: List[dict]) -> bool:
        """
        检验单调性

        Args:
            quantile_returns: 分层收益

        Returns:
            是否单调
        """
        if len(quantile_returns) < 3:
            return False

        returns = [q["annual_return"] for q in quantile_returns]

        # 检查是否严格递增或递减
        increasing = all(returns[i] <= returns[i + 1] for i in range(len(returns) - 1))
        decreasing = all(returns[i] >= returns[i + 1] for i in range(len(returns) - 1))

        return increasing or decreasing

    def _calc_turnover_rate(
        self,
        factor_values: pd.DataFrame,
        n_quantiles: int
    ) -> float:
        """
        计算因子换手率

        Args:
            factor_values: 因子值
            n_quantiles: 分组数量

        Returns:
            换手率 (0-1)
        """
        dates = factor_values.index.tolist()
        if len(dates) < 2:
            return 0

        turnover_count = 0
        total_checks = 0

        # 取最高组，检查相邻两期的重合度
        prev_top = set()

        for date in dates[:20]:  # 取前20期计算
            fv = factor_values.loc[date].dropna()
            if len(fv) < n_quantiles * 10:
                continue

            try:
                groups = pd.qcut(fv, n_quantiles, labels=False, duplicates='drop') + 1
            except:
                continue

            top_stocks = set(groups[groups == n_quantiles].index)

            if prev_top:
                # 计算换手
                changed = len(top_stocks - prev_top)
                turnover_count += changed
                total_checks += len(top_stocks)

            prev_top = top_stocks

        return turnover_count / total_checks if total_checks > 0 else 0

    def _calc_in_out_sample(
        self,
        factor_values: pd.DataFrame,
        future_returns: pd.DataFrame,
        start_date: str,
        end_date: str
    ) -> dict:
        """
        计算样本内外对比

        Args:
            factor_values: 因子值
            future_returns: 未来收益率
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            样本内外对比结果
        """
        dates = factor_values.index.tolist()
        if len(dates) < 20:
            return None

        # 按70/30分割
        split_idx = int(len(dates) * 0.7)
        in_sample_dates = dates[:split_idx]
        out_sample_dates = dates[split_idx:]

        # 计算样本内IC
        in_sample_ic = []
        for date in in_sample_dates:
            fv = factor_values.loc[date].dropna()
            fr = future_returns.loc[date].dropna()
            common = fv.index.intersection(fr.index)
            if len(common) >= 10:
                ic, _ = spearmanr(fv[common].values, fr[common].values)
                if not np.isnan(ic):
                    in_sample_ic.append(ic)

        # 计算样本外IC
        out_sample_ic = []
        for date in out_sample_dates:
            fv = factor_values.loc[date].dropna()
            fr = future_returns.loc[date].dropna()
            common = fv.index.intersection(fr.index)
            if len(common) >= 10:
                ic, _ = spearmanr(fv[common].values, fr[common].values)
                if not np.isnan(ic):
                    out_sample_ic.append(ic)

        in_sample_ic_mean = np.mean(in_sample_ic) if in_sample_ic else 0
        out_sample_ic_mean = np.mean(out_sample_ic) if out_sample_ic else 0

        # 过拟合判断
        overfitting_warning = False
        warning_message = None

        if in_sample_ic_mean > 0 and out_sample_ic_mean < in_sample_ic_mean * 0.5:
            overfitting_warning = True
            warning_message = "样本外IC均值 < 样本内的50%，可能存在过拟合"

        return {
            "in_sample": {"ic_mean": in_sample_ic_mean},
            "out_sample": {"ic_mean": out_sample_ic_mean},
            "overfitting_warning": overfitting_warning,
            "warning_message": warning_message
        }

    def _calc_rating(
        self,
        ic_mean: float,
        ir: float,
        ic_positive_rate: float,
        long_short_annual: float,
        monotonicity: bool
    ) -> int:
        """
        计算综合评级 (1-5星)

        Args:
            ic_mean: IC均值
            ir: IR值
            ic_positive_rate: IC>0比例
            long_short_annual: 多空年化收益
            monotonicity: 是否单调

        Returns:
            评级 1-5
        """
        score = 0

        # IC均值评分
        if abs(ic_mean) >= 0.05:
            score += 2
        elif abs(ic_mean) >= 0.03:
            score += 1

        # IR评分
        if ir >= 0.5:
            score += 2
        elif ir >= 0.3:
            score += 1

        # IC>0比例
        if ic_positive_rate >= 0.6:
            score += 1

        # 多空收益
        if long_short_annual >= 0.15:
            score += 2
        elif long_short_annual >= 0.10:
            score += 1

        # 单调性
        if monotonicity:
            score += 1

        # 转换为1-5星
        if score >= 7:
            return 5
        elif score >= 5:
            return 4
        elif score >= 3:
            return 3
        elif score >= 1:
            return 2
        else:
            return 1

    def _save_analysis_data(self, factor_id: int, analysis_type: str, data: any):
        """保存分析数据"""
        analysis = FactorAnalysis(
            factor_id=factor_id,
            analysis_type=analysis_type,
            data=json.dumps(data)
        )
        self.db.add(analysis)
        self.db.commit()
