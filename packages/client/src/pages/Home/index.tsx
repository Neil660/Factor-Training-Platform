import { Typography, Card, Row, Col, Statistic, Spin, Button } from 'antd';
import { useNavigate } from 'react-router-dom';
import { useEffect, useState } from 'react';
import {
  DatabaseOutlined, ExperimentOutlined,
  BarChartOutlined, LineChartOutlined
} from '@ant-design/icons';
import { dataApi } from '../../services/api';
import type { DataOverview } from '../../types';

const { Title, Text } = Typography;

export default function Home() {
  const navigate = useNavigate();
  const [overview, setOverview] = useState<DataOverview | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const data = await dataApi.overview();
        setOverview(data);
      } catch {
        // ignore
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  return (
    <div style={{ maxWidth: 1000, margin: '40px auto' }}>
      <div style={{ textAlign: 'center', marginBottom: 48 }}>
        <Title level={1} style={{ marginBottom: 8 }}>因子选股平台</Title>
        <Title level={3} style={{ fontWeight: 400, color: '#8c8c8c', marginTop: 0 }}>
          StockSelection v4.0
        </Title>
        <Text type="secondary" style={{ display: 'block', marginBottom: 16 }}>
          公式化因子定义 · IC/IR分析 · 分层回测 · 模拟交易
        </Text>
      </div>

      {/* 数据概览 */}
      <Card title="数据概览" style={{ marginBottom: 24 }}>
        {loading ? (
          <div style={{ textAlign: 'center', padding: 24 }}><Spin /></div>
        ) : overview ? (
          <Row gutter={[24, 16]}>
            <Col span={6}>
              <Statistic title="股票总数" value={overview.stock_count} />
            </Col>
            <Col span={6}>
              <Statistic title="K线记录" value={overview.kline_count} />
            </Col>
            <Col span={6}>
              <Statistic
                title="数据范围"
                value={overview.date_range ? `${overview.date_range[0]} ~ ${overview.date_range[1]}` : '暂无'}
              />
            </Col>
            <Col span={6}>
              <Statistic title="数据库大小" value={overview.db_size_mb} suffix="MB" />
            </Col>
          </Row>
        ) : (
          <div style={{ textAlign: 'center', padding: 24 }}>
            <Text type="secondary">暂无数据，请先初始化数据</Text>
            <Button
              type="primary"
              style={{ marginTop: 16 }}
              onClick={() => navigate('/data')}
            >
              前往数据管理
            </Button>
          </div>
        )}
      </Card>

      {/* 快速入口 */}
      <Row gutter={[24, 24]}>
        <Col span={6}>
          <Card
            hoverable
            style={{ textAlign: 'center', cursor: 'pointer' }}
            onClick={() => navigate('/data')}
          >
            <DatabaseOutlined style={{ fontSize: 48, color: '#1677ff', marginBottom: 16 }} />
            <Title level={4}>数据管理</Title>
            <Text type="secondary">管理全A股数据</Text>
          </Card>
        </Col>
        <Col span={6}>
          <Card
            hoverable
            style={{ textAlign: 'center', cursor: 'pointer' }}
            onClick={() => navigate('/factor-lab')}
          >
            <ExperimentOutlined style={{ fontSize: 48, color: '#52c41a', marginBottom: 16 }} />
            <Title level={4}>因子实验室</Title>
            <Text type="secondary">定义和验证因子</Text>
          </Card>
        </Col>
        <Col span={6}>
          <Card
            hoverable
            style={{ textAlign: 'center', cursor: 'pointer' }}
            onClick={() => navigate('/factor-compare')}
          >
            <BarChartOutlined style={{ fontSize: 48, color: '#faad14', marginBottom: 16 }} />
            <Title level={4}>因子对比</Title>
            <Text type="secondary">对比因子优劣</Text>
          </Card>
        </Col>
        <Col span={6}>
          <Card
            hoverable
            style={{ textAlign: 'center', cursor: 'pointer' }}
            onClick={() => navigate('/backtest')}
          >
            <LineChartOutlined style={{ fontSize: 48, color: '#f5222d', marginBottom: 16 }} />
            <Title level={4}>模拟回测</Title>
            <Text type="secondary">验证策略收益</Text>
          </Card>
        </Col>
      </Row>

      {/* 核心理念 */}
      <Card style={{ marginTop: 24 }}>
        <Title level={4}>核心理念</Title>
        <Row gutter={[24, 16]}>
          <Col span={8}>
            <div style={{ padding: 16, backgroundColor: '#1a1a1a', borderRadius: 8 }}>
              <Title level={5} style={{ color: '#1677ff' }}>数据自治</Title>
              <Text type="secondary">全A股数据本地化，不依赖在线查询</Text>
            </div>
          </Col>
          <Col span={8}>
            <div style={{ padding: 16, backgroundColor: '#1a1a1a', borderRadius: 8 }}>
              <Title level={5} style={{ color: '#52c41a' }}>因子驱动</Title>
              <Text type="secondary">以因子为中心，公式化定义选股逻辑</Text>
            </div>
          </Col>
          <Col span={8}>
            <div style={{ padding: 16, backgroundColor: '#1a1a1a', borderRadius: 8 }}>
              <Title level={5} style={{ color: '#faad14' }}>科学验证</Title>
              <Text type="secondary">IC/IR分析、分层回测、样本外测试</Text>
            </div>
          </Col>
        </Row>
      </Card>
    </div>
  );
}
