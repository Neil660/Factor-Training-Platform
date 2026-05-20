import axios from 'axios';
import { message } from 'antd';
import type {
  StockSearchResult,
  StockQuote,
  KlineData,
  FundamentalData,
  SyncStatus,
  DataOverview,
  Factor,
  FactorTemplate,
  FormulaValidation,
  AnalysisResult,
  AnalysisStatus,
  FactorCompareResult,
  BacktestConfig,
  BacktestStatus,
  BacktestResult,
  TradeRecord,
  EquityCurvePoint,
} from '../types';

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
});

// 响应拦截器：统一错误处理
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const msg = error.response?.data?.detail || error.response?.data?.error || '网络异常，请稍后重试';
    message.error(msg);
    return Promise.reject(error);
  }
);

// ========== 数据管理 ==========

export const dataApi = {
  init: (force: boolean = false, years: number = 5): Promise<{ message: string }> =>
    api.post('/data/init', { force, years }),

  update: (): Promise<{ message: string }> =>
    api.post('/data/update'),

  status: (): Promise<SyncStatus> =>
    api.get('/data/status'),

  overview: (): Promise<DataOverview> =>
    api.get('/data/overview'),
};

// ========== 股票相关 ==========

export const stockApi = {
  search: (q: string): Promise<StockSearchResult[]> =>
    api.get('/stocks/search', { params: { q } }),

  info: (code: string): Promise<StockSearchResult> =>
    api.get(`/stocks/${code}/info`),

  kline: (code: string, params?: { start?: string; end?: string }): Promise<KlineData[]> =>
    api.get(`/stocks/${code}/kline`, { params }),

  fundamental: (code: string): Promise<FundamentalData> =>
    api.get(`/stocks/${code}/fundamental`),
};

// ========== 因子相关 ==========

export const factorApi = {
  list: (): Promise<Factor[]> =>
    api.get('/factors'),

  get: (id: number): Promise<Factor> =>
    api.get(`/factors/${id}`),

  create: (data: {
    name: string;
    description?: string;
    formula: string;
    params?: any;
  }): Promise<Factor> =>
    api.post('/factors', data),

  update: (id: number, data: {
    name?: string;
    description?: string;
    formula?: string;
    params?: any;
  }): Promise<Factor> =>
    api.put(`/factors/${id}`, data),

  delete: (id: number): Promise<void> =>
    api.delete(`/factors/${id}`),

  clone: (id: number): Promise<Factor> =>
    api.post(`/factors/${id}/clone`),

  validateFormula: (formula: string): Promise<FormulaValidation> =>
    api.post('/factors/validate-formula', null, { params: { formula } }),

  templates: (): Promise<FactorTemplate[]> =>
    api.get('/factors/templates'),
};

// ========== 因子分析 ==========

export const analysisApi = {
  run: (data: {
    factor_id: number;
    start_date: string;
    end_date: string;
    stock_pool?: string;
    n_quantiles?: number;
    rebalance_freq?: string;
  }): Promise<AnalysisStatus> =>
    api.post('/analysis/run', data),

  status: (factorId: number): Promise<AnalysisStatus> =>
    api.get(`/analysis/${factorId}/status`),

  result: (factorId: number): Promise<AnalysisResult> =>
    api.get(`/analysis/${factorId}/result`),

  icSeries: (factorId: number): Promise<{ date: string; ic: number }[]> =>
    api.get(`/analysis/${factorId}/ic-series`),

  quantileReturns: (factorId: number): Promise<any[]> =>
    api.get(`/analysis/${factorId}/quantile-returns`),

  compare: (factorIds: number[], startDate: string, endDate: string): Promise<FactorCompareResult> =>
    api.post('/analysis/compare', { factor_ids: factorIds, start_date: startDate, end_date: endDate }),
};

// ========== 回测相关 ==========

export const backtestApi = {
  run: (config: BacktestConfig): Promise<BacktestStatus> =>
    api.post('/backtest/run', { config }),

  status: (id: number): Promise<BacktestStatus> =>
    api.get(`/backtest/${id}/status`),

  result: (id: number): Promise<BacktestResult> =>
    api.get(`/backtest/${id}/result`),

  trades: (id: number): Promise<TradeRecord[]> =>
    api.get(`/backtest/${id}/trades`),

  equityCurve: (id: number): Promise<EquityCurvePoint[]> =>
    api.get(`/backtest/${id}/equity-curve`),
};

export default api;
