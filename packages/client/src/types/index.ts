// ========== 股票相关 ==========

// 股票搜索结果
export interface StockSearchResult {
  code: string;
  name: string;
  market: 'SH' | 'SZ';
  industry?: string;
  list_date?: string;
  is_st: number;
}

// 实时行情
export interface StockQuote {
  code: string;
  name: string;
  market: string;
  price: number;
  change: number;
  changePercent: number;
  open: number;
  prevClose: number;
  high: number;
  low: number;
  volume: number;
  amount: number;
  turnover: number;
  pe?: number;
  pb?: number;
  market_cap?: number;
}

// K线数据点
export interface KlineData {
  date: string;
  open: number;
  close: number;
  high: number;
  low: number;
  volume: number;
  amount: number;
  turnover?: number;
  pct_change?: number;
  amplitude?: number;
}

// 基本面数据
export interface FundamentalData {
  pe_ttm?: number;
  pb?: number;
  ps_ttm?: number;
  market_cap?: number;
  float_cap?: number;
  roe?: number;
  roa?: number;
  revenue_growth?: number;
  profit_growth?: number;
  dividend_yield?: number;
}

// ========== 数据管理相关 ==========

// 同步状态
export interface SyncStatus {
  id: number;
  sync_type: string;
  status: 'never' | 'running' | 'completed' | 'failed';
  total_stocks: number;
  synced_stocks: number;
  start_time?: string;
  end_time?: string;
  last_stock?: string;
  error_message?: string;
  progress: number;
}

// 数据概览
export interface DataOverview {
  stock_count: number;
  kline_count: number;
  date_range: [string, string];
  db_size_mb: number;
  last_update?: string;
}

// ========== 因子相关 ==========

// 因子验证参数
export interface FactorParams {
  stock_pool: string;
  rebalance_freq: 'daily' | 'weekly' | 'monthly';
  n_quantiles: number;
  benchmark: string;
  in_sample_start?: string;
  in_sample_end?: string;
  out_sample_start?: string;
  out_sample_end?: string;
}

// 验证结果
export interface ValidationResult {
  ic_mean?: number;
  ic_std?: number;
  ir?: number;
  ic_positive_rate?: number;
  long_short_annual?: number;
  monotonicity?: boolean;
  rating?: number;
}

// 因子（新版本）
export interface Factor {
  id: number;
  name: string;
  description?: string;
  formula: string;
  params: FactorParams;
  status: 'draft' | 'validated' | 'archived';
  validation_result?: ValidationResult;
  created_at: string;
  updated_at: string;
}

// 因子模板
export interface FactorTemplate {
  name: string;
  description: string;
  formula: string;
  category: string;
}

// 公式校验结果
export interface FormulaValidation {
  valid: boolean;
  error_message?: string;
  parsed_variables: string[];
  parsed_operators: string[];
}

// ========== 因子分析相关 ==========

// IC数据点
export interface ICDataPoint {
  date: string;
  ic: number;
}

// 分层收益
export interface QuantileReturn {
  group: number;
  annual_return: number;
  cum_return: number;
}

// 样本内外对比
export interface InOutSampleResult {
  in_sample: { ic_mean: number };
  out_sample: { ic_mean: number };
  overfitting_warning: boolean;
  warning_message?: string;
}

// 因子分析结果
export interface AnalysisResult {
  factor_id: number;
  factor_name: string;
  ic_mean: number;
  ic_std: number;
  ir: number;
  ic_positive_rate: number;
  long_short_annual: number;
  quantile_returns: QuantileReturn[];
  monotonicity: boolean;
  turnover_rate: number;
  in_out_sample?: InOutSampleResult;
  rating: number;
  ic_series: ICDataPoint[];
}

// 分析状态
export interface AnalysisStatus {
  factor_id: number;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
}

// 因子对比结果
export interface FactorCompareResult {
  factors: Array<{
    factor_id: number;
    factor_name: string;
    formula: string;
    ic_mean: number;
    ir: number;
    long_short_annual: number;
    [key: string]: any;
  }>;
}

// ========== 回测相关 ==========

// 交易规则
export interface TradeRules {
  commission_rate: number;
  slippage: number;
  stamp_tax_rate: number;
  position_sizing: 'equal_weight' | 'equal_amount';
  max_positions: number;
}

// 回测配置
export interface BacktestConfig {
  factor_id: number;
  stock_pool: string;
  start_date: string;
  end_date: string;
  initial_capital: number;
  rebalance_freq: string;
  select_method: string;
  top_n: number;
  trade_rules: TradeRules;
}

// 回测指标
export interface BacktestMetrics {
  total_return: number;
  annual_return: number;
  max_drawdown: number;
  sharpe_ratio: number;
  calmar_ratio: number;
  sortino_ratio: number;
  win_rate: number;
  profit_loss_ratio: number;
  trade_count: number;
  total_commission: number;
  total_slippage: number;
  total_stamp_tax: number;
}

// 回测状态
export interface BacktestStatus {
  backtest_id: number;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
}

// 回测结果
export interface BacktestResult {
  backtest_id: number;
  config: BacktestConfig;
  metrics: BacktestMetrics;
  status: string;
}

// 交易记录
export interface TradeRecord {
  id: number;
  stock_code: string;
  stock_name: string;
  trade_date: string;
  direction: 'BUY' | 'SELL';
  price: number;
  quantity: number;
  amount: number;
  commission: number;
  slippage_cost: number;
  stamp_tax: number;
  pnl?: number;
  pnl_rate?: number;
  reason?: string;
}

// 收益曲线数据点
export interface EquityCurvePoint {
  date: string;
  total_assets: number;
  daily_return: number;
  cum_return: number;
  benchmark_return?: number;
}
