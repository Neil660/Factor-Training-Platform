import ReactECharts from 'echarts-for-react';
import type { EquityCurvePoint } from '../../types';

interface Props {
  data: EquityCurvePoint[];
  benchmarkData?: EquityCurvePoint[];
}

export default function EquityCurve({ data, benchmarkData }: Props) {
  if (!data || data.length === 0) {
    return <div>暂无数据</div>;
  }

  const dates = data.map(d => d.date);
  const cumReturns = data.map(d => d.cum_return * 100);
  const benchmarkReturns = benchmarkData?.map(d => d.cum_return * 100);

  const series: any[] = [
    {
      name: '策略收益',
      type: 'line',
      data: cumReturns,
      lineStyle: { color: '#1677ff' },
      itemStyle: { color: '#1677ff' },
      showSymbol: false,
      areaStyle: {
        color: {
          type: 'linear',
          x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(22, 119, 255, 0.3)' },
            { offset: 1, color: 'rgba(22, 119, 255, 0)' },
          ],
        },
      },
    },
  ];

  if (benchmarkReturns) {
    series.push({
      name: '基准收益',
      type: 'line',
      data: benchmarkReturns,
      lineStyle: { color: '#8c8c8c', type: 'dashed' },
      itemStyle: { color: '#8c8c8c' },
      showSymbol: false,
    });
  }

  const option = {
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const date = params[0].axisValue;
        let html = `${date}<br/>`;
        params.forEach((p: any) => {
          html += `${p.seriesName}: ${p.value.toFixed(2)}%<br/>`;
        });
        return html;
      },
    },
    legend: {
      data: series.map(s => s.name),
      textStyle: { color: '#e8e8e8' },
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
      name: '累计收益(%)',
      axisLabel: {
        formatter: '{value}%',
      },
    },
    series,
  };

  return (
    <div>
      <ReactECharts option={option} style={{ height: 400 }} />
    </div>
  );
}
