import { useState } from 'react';
import { Input, Tag, Tooltip } from 'antd';
import type { FormulaValidation } from '../../types';

const { TextArea } = Input;

// 变量提示
const VARIABLE_HINTS: Record<string, string> = {
  open: '开盘价',
  close: '收盘价',
  high: '最高价',
  low: '最低价',
  volume: '成交量',
  amount: '成交额',
  turnover: '换手率',
  pct_change: '涨跌幅',
  pe: '市盈率(TTM)',
  pb: '市净率',
  ps: '市销率',
  roe: '净资产收益率',
  roa: '总资产收益率',
  market_cap: '总市值',
  float_cap: '流通市值',
};

// 算子提示
const OPERATOR_HINTS: Record<string, string> = {
  rank: '截面排名(0~1)',
  zscore: '截面标准化',
  quantile: '截面分位数分组',
  delay: '取d天前的值',
  delta: 'x - delay(x, d)',
  ts_mean: 'd日移动平均',
  ts_std: 'd日标准差',
  ts_min: 'd日最低值',
  ts_max: 'd日最高值',
  ts_rank: 'd日时序排名',
  ts_sum: 'd日求和',
  ts_corr: 'd日相关系数',
  ts_cov: 'd日协方差',
  decay_linear: 'd日线性衰减加权',
  abs: '绝对值',
  log: '自然对数',
  sign: '符号函数(-1,0,1)',
  pow: '幂运算',
  if_else: '条件选择',
};

interface Props {
  value: string;
  onChange: (value: string) => void;
  onValidate: () => void;
  validation: FormulaValidation | null;
}

export default function FactorEditor({ value, onChange, onValidate, validation }: Props) {
  const [showHelp, setShowHelp] = useState(false);

  return (
    <div>
      <TextArea
        value={value}
        onChange={e => onChange(e.target.value)}
        placeholder="输入因子公式，如: rank(1/pe) * 0.6 + rank(delta(close, 20) / delay(close, 20)) * 0.4"
        rows={4}
        style={{
          fontFamily: 'monospace',
          fontSize: 14,
          backgroundColor: '#1a1a1a',
          color: '#e8e8e8',
          border: validation?.valid === false ? '1px solid #ff4d4f' : '1px solid #303030',
        }}
        onPressEnter={e => {
          if (e.ctrlKey) {
            onValidate();
          }
        }}
      />

      <div style={{ marginTop: 8, display: 'flex', justifyContent: 'space-between' }}>
        <div>
          <span
            style={{ color: '#1677ff', cursor: 'pointer', fontSize: 12 }}
            onClick={() => setShowHelp(!showHelp)}
          >
            {showHelp ? '收起帮助' : '展开帮助'}
          </span>
        </div>
        <div style={{ fontSize: 12, color: '#8c8c8c' }}>
          Ctrl+Enter 校验公式
        </div>
      </div>

      {showHelp && (
        <div style={{ marginTop: 12, padding: 12, backgroundColor: '#1a1a1a', borderRadius: 4 }}>
          <div style={{ marginBottom: 8 }}>
            <strong>变量：</strong>
            {Object.entries(VARIABLE_HINTS).map(([key, desc]) => (
              <Tooltip key={key} title={desc}>
                <Tag color="blue" style={{ marginBottom: 4 }}>{key}</Tag>
              </Tooltip>
            ))}
          </div>
          <div>
            <strong>算子：</strong>
            {Object.entries(OPERATOR_HINTS).map(([key, desc]) => (
              <Tooltip key={key} title={desc}>
                <Tag color="green" style={{ marginBottom: 4 }}>{key}</Tag>
              </Tooltip>
            ))}
          </div>
        </div>
      )}

      {validation && !validation.valid && (
        <div style={{ marginTop: 8, color: '#ff4d4f', fontSize: 12 }}>
          {validation.error_message}
        </div>
      )}
    </div>
  );
}
