import ReactECharts from 'echarts-for-react';
import type { QuantileReturn } from '../../types';

interface Props {
  data: QuantileReturn[];
}

export default function QuantileChart({ data }: Props) {
  if (!data || data.length === 0) {
    return <div>暂无数据</div>;
  }

  const groups = data.map(d => `Q${d.group}`);
  const annualReturns = data.map(d => d.annual_return * 100);
  const cumReturns = data.map(d => d.cum_return * 100);

  // 检查单调性
  const isMonotonic = annualReturns.every((v, i, arr) =>
    i === 0 || v >= arr[i - 1] || v <= arr[i - 1]
  );

  // 计算多空收益
  const longShort = annualReturns[annualReturns.length - 1] - annualReturns[0];

  const option = {
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const idx = params[0].dataIndex;
        return `${groups[idx]}<br/>年化收益: ${annualReturns[idx].toFixed(1)}%<br/>累计收益: ${cumReturns[idx].toFixed(1)}%`;
      },
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true,
    },
    xAxis: {
      type: 'category',
      data: groups,
    },
    yAxis: {
      type: 'value',
      name: '收益率(%)',
      axisLabel: {
        formatter: '{value}%',
      },
    },
    series: [
      {
        name: '年化收益',
        type: 'bar',
        data: annualReturns.map((v) => ({
          value: v,
          itemStyle: {
            color: v > 0 ? '#52c41a' : '#f5222d',
          },
        })),
        label: {
          show: true,
          position: 'top',
          formatter: (params: any) => `${params.value.toFixed(1)}%`,
        },
      },
    ],
  };

  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <span>多空年化收益: <strong style={{ color: longShort > 0 ? '#52c41a' : '#f5222d' }}>
          {longShort > 0 ? '+' : ''}{longShort.toFixed(1)}%
        </strong></span>
        <span style={{ marginLeft: 24 }}>
          单调性: {isMonotonic ? '✅ 良好' : '❌ 不佳'}
        </span>
      </div>
      <ReactECharts option={option} style={{ height: 400 }} />
    </div>
  );
}
