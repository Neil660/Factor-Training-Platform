import ReactECharts from 'echarts-for-react';
import type { ICDataPoint } from '../../types';

interface Props {
  data: ICDataPoint[];
}

export default function ICChart({ data }: Props) {
  if (!data || data.length === 0) {
    return <div>暂无数据</div>;
  }

  const dates = data.map(d => d.date);
  const icValues = data.map(d => d.ic);
  const icMean = icValues.reduce((s, v) => s + v, 0) / icValues.length;

  const option = {
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const point = params[0];
        return `${point.axisValue}<br/>IC: ${point.value.toFixed(4)}`;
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
      data: dates,
      axisLabel: {
        rotate: 45,
        fontSize: 10,
      },
    },
    yAxis: {
      type: 'value',
      name: 'IC',
      axisLabel: {
        formatter: (v: number) => v.toFixed(3),
      },
    },
    series: [
      {
        name: 'IC',
        type: 'bar',
        data: icValues.map(v => ({
          value: v,
          itemStyle: {
            color: v > 0 ? '#52c41a' : '#f5222d',
          },
        })),
      },
      {
        name: 'IC均值',
        type: 'line',
        data: dates.map(() => icMean),
        lineStyle: {
          color: '#1677ff',
          type: 'dashed',
        },
        symbol: 'none',
      },
    ],
  };

  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <span>IC均值: <strong>{icMean.toFixed(4)}</strong></span>
        <span style={{ marginLeft: 24 }}>
          IC&gt;0占比: <strong>{((icValues.filter(v => v > 0).length / icValues.length) * 100).toFixed(1)}%</strong>
        </span>
      </div>
      <ReactECharts option={option} style={{ height: 400 }} />
    </div>
  );
}
