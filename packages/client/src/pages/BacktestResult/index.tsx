import { useState, useEffect, useCallback } from 'react';
import { useParams } from 'react-router-dom';
import { Card, Progress, Typography, Table, Statistic, Row, Col, Spin, Tag, Alert } from 'antd';
import { backtestApi } from '../../services/api';
import EquityCurve from '../../components/EquityCurve';
import type { BacktestResult as BacktestResultType, BacktestMetrics, TradeRecord, EquityCurvePoint } from '../../types';

const { Title, Text } = Typography;

function formatPercent(v: number): string {
  return (v * 100).toFixed(2) + '%';
}

function formatMoney(v: number): string {
  return '¥' + v.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

export default function BacktestResult() {
  const { id } = useParams<{ id: string }>();
  const [result, setResult] = useState<BacktestResultType | null>(null);
  const [trades, setTrades] = useState<TradeRecord[]>([]);
  const [equityCurve, setEquityCurve] = useState<EquityCurvePoint[]>([]);
  const [status, setStatus] = useState<string>('pending');
  const [progress, setProgress] = useState(0);
  const [error] = useState<string>('');
  const [loading, setLoading] = useState(true);

  const fetchStatus = useCallback(async () => {
    if (!id) return;
    try {
      const data = await backtestApi.status(Number(id));
      setStatus(data.status);
      setProgress(data.progress || 0);

      if (data.status === 'completed') {
        const [resultData, tradesData, curveData] = await Promise.all([
          backtestApi.result(Number(id)),
          backtestApi.trades(Number(id)),
          backtestApi.equityCurve(Number(id)),
        ]);
        setResult(resultData as BacktestResultType);
        setTrades(tradesData as TradeRecord[]);
        setEquityCurve(curveData as EquityCurvePoint[]);
      }
    } catch {
      // error handled
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchStatus();

    // 轮询进度
    if (status === 'pending' || status === 'running') {
      const timer = setInterval(fetchStatus, 2000);
      return () => clearInterval(timer);
    }
  }, [id, status, fetchStatus]);

  // 交易明细表格列
  const tradeColumns = [
    { title: '日期', dataIndex: 'trade_date', key: 'date', width: 100 },
    { title: '代码', dataIndex: 'stock_code', key: 'code', width: 80 },
    { title: '名称', dataIndex: 'stock_name', key: 'name', width: 100 },
    {
      title: '操作', dataIndex: 'direction', key: 'direction', width: 60,
      render: (v: string) => (
        <Tag color={v === 'BUY' ? '#f5222d' : '#52c41a'}>{v === 'BUY' ? '买入' : '卖出'}</Tag>
      ),
    },
    {
      title: '价格', dataIndex: 'price', key: 'price', width: 100,
      render: (v: number) => v.toFixed(2),
    },
    {
      title: '数量', dataIndex: 'quantity', key: 'qty', width: 80,
      render: (v: number) => v.toLocaleString() + '股',
    },
    {
      title: '金额', dataIndex: 'amount', key: 'amount', width: 110,
      render: (v: number) => formatMoney(v),
    },
    {
      title: '佣金', dataIndex: 'commission', key: 'commission', width: 80,
      render: (v: number | null) => v ? formatMoney(v) : '-',
    },
    {
      title: '滑点', dataIndex: 'slippage_cost', key: 'slippage', width: 80,
      render: (v: number | null) => v ? formatMoney(v) : '-',
    },
    {
      title: '印花税', dataIndex: 'stamp_tax', key: 'stamp_tax', width: 80,
      render: (v: number | null) => v ? formatMoney(v) : '-',
    },
    {
      title: '盈亏', dataIndex: 'pnl', key: 'pnl', width: 110,
      render: (v: number | null) => {
        if (v === null) return '-';
        const color = v > 0 ? '#f5222d' : v < 0 ? '#52c41a' : '#e8e8e8';
        return <span style={{ color }}>{formatMoney(v)}</span>;
      },
    },
    {
      title: '盈亏率', dataIndex: 'pnl_rate', key: 'pnl_rate', width: 80,
      render: (v: number | null) => {
        if (v === null) return '-';
        const color = v > 0 ? '#f5222d' : v < 0 ? '#52c41a' : '#e8e8e8';
        return <span style={{ color }}>{formatPercent(v)}</span>;
      },
    },
    {
      title: '原因', dataIndex: 'reason', key: 'reason', width: 80,
      render: (v: string | null) => v || '-',
    },
  ];

  if (loading) {
    return <div style={{ textAlign: 'center', padding: 60 }}><Spin size="large" /></div>;
  }

  if (error) {
    return <Alert type="error" message="回测失败" description={error} showIcon />;
  }

  if (status === 'pending' || status === 'running') {
    return (
      <div style={{ textAlign: 'center', padding: 60 }}>
        <Title level={3}>回测进行中...</Title>
        <Progress percent={progress} status="active" style={{ maxWidth: 400, margin: '24px auto' }} />
        <Text type="secondary">预计剩余时间：{Math.max(1, Math.round((100 - progress) / 10))} 秒</Text>
      </div>
    );
  }

  const metrics = result?.metrics as BacktestMetrics;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <Title level={2}>回测结果 #{id}</Title>

      {/* 核心指标 */}
      <Card title="核心指标">
        <Row gutter={[24, 16]}>
          <Col span={6}>
            <Statistic
              title="总收益率"
              value={formatPercent(metrics.total_return)}
              valueStyle={{ color: metrics.total_return > 0 ? '#f5222d' : '#52c41a' }}
            />
          </Col>
          <Col span={6}>
            <Statistic
              title="年化收益率"
              value={formatPercent(metrics.annual_return)}
              valueStyle={{ color: metrics.annual_return > 0 ? '#f5222d' : '#52c41a' }}
            />
          </Col>
          <Col span={6}>
            <Statistic
              title="最大回撤"
              value={formatPercent(-metrics.max_drawdown)}
              valueStyle={{ color: '#52c41a' }}
            />
          </Col>
          <Col span={6}>
            <Statistic title="夏普比率" value={metrics.sharpe_ratio.toFixed(2)} />
          </Col>
          <Col span={6}>
            <Statistic title="Calmar比率" value={metrics.calmar_ratio?.toFixed(2) ?? '-'} />
          </Col>
          <Col span={6}>
            <Statistic title="Sortino比率" value={metrics.sortino_ratio?.toFixed(2) ?? '-'} />
          </Col>
          <Col span={6}>
            <Statistic title="胜率" value={formatPercent(metrics.win_rate)} />
          </Col>
          <Col span={6}>
            <Statistic title="盈亏比" value={metrics.profit_loss_ratio.toFixed(2) + ':1'} />
          </Col>
          <Col span={6}>
            <Statistic title="交易次数" value={metrics.trade_count} />
          </Col>
        </Row>
      </Card>

      {/* 交易成本 */}
      <Card title="交易成本">
        <Row gutter={[24, 16]}>
          <Col span={8}>
            <Statistic title="总佣金" value={formatMoney(metrics.total_commission ?? 0)} />
          </Col>
          <Col span={8}>
            <Statistic title="总滑点成本" value={formatMoney(metrics.total_slippage ?? 0)} />
          </Col>
          <Col span={8}>
            <Statistic title="总印花税" value={formatMoney(metrics.total_stamp_tax ?? 0)} />
          </Col>
        </Row>
      </Card>

      {/* 收益曲线 */}
      <Card title="收益曲线">
        {equityCurve.length > 0 ? (
          <EquityCurve data={equityCurve} />
        ) : (
          <div style={{ textAlign: 'center', padding: 40, color: '#8c8c8c' }}>暂无数据</div>
        )}
      </Card>

      {/* 交易明细 */}
      <Card title="交易明细">
        <Table
          dataSource={trades}
          columns={tradeColumns}
          rowKey="id"
          size="small"
          pagination={{ pageSize: 20 }}
          scroll={{ x: 1000 }}
        />
      </Card>
    </div>
  );
}
