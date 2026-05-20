import { useState, useEffect, useCallback } from 'react';
import { Card, Button, Empty, Typography, Space, Tag, Popconfirm, message } from 'antd';
import {
  PlusOutlined, EditOutlined, DeleteOutlined,
  ExperimentOutlined, CopyOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { factorApi } from '../../services/api';
import type { Factor } from '../../types';

const { Title, Text } = Typography;

export default function FactorList() {
  const navigate = useNavigate();
  const [factors, setFactors] = useState<Factor[]>([]);
  const [loading, setLoading] = useState(false);

  const fetchFactors = useCallback(async () => {
    setLoading(true);
    try {
      const data = await factorApi.list();
      setFactors(data);
    } catch {
      // error handled by interceptor
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchFactors();
  }, [fetchFactors]);

  const handleDelete = async (id: number) => {
    try {
      await factorApi.delete(id);
      message.success('因子已删除');
      fetchFactors();
    } catch {
      // error handled by interceptor
    }
  };

  const handleClone = async (id: number) => {
    try {
      await factorApi.clone(id);
      message.success('因子已克隆');
      fetchFactors();
    } catch {
      // error handled by interceptor
    }
  };

  const getStatusTag = (status: string) => {
    switch (status) {
      case 'validated':
        return <Tag color="success">已验证</Tag>;
      case 'draft':
        return <Tag color="default">草稿</Tag>;
      case 'archived':
        return <Tag color="warning">已归档</Tag>;
      default:
        return <Tag>{status}</Tag>;
    }
  };

  const getRatingStars = (rating?: number) => {
    if (!rating) return '-';
    return '⭐'.repeat(rating);
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={2} style={{ margin: 0 }}>因子列表</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => navigate('/factor-lab')}>
          新建因子
        </Button>
      </div>

      {factors.length === 0 && !loading ? (
        <Empty description="还没有因子，点击创建第一个因子">
          <Button type="primary" onClick={() => navigate('/factor-lab')}>新建因子</Button>
        </Empty>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(350px, 1fr))', gap: 16 }}>
          {factors.map((factor) => (
            <Card
              key={factor.id}
              hoverable
              actions={[
                <Button
                  type="link"
                  icon={<EditOutlined />}
                  onClick={() => navigate(`/factor-lab/${factor.id}`)}
                >
                  编辑
                </Button>,
                <Button
                  type="link"
                  icon={<CopyOutlined />}
                  onClick={() => handleClone(factor.id)}
                >
                  克隆
                </Button>,
                <Popconfirm title="确认删除此因子？" onConfirm={() => handleDelete(factor.id)}>
                  <Button type="link" danger icon={<DeleteOutlined />}>删除</Button>
                </Popconfirm>,
              ]}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 8 }}>
                <Title level={4} style={{ margin: 0 }}>{factor.name}</Title>
                {getStatusTag(factor.status)}
              </div>

              {factor.description && (
                <Text type="secondary" style={{ display: 'block', marginBottom: 12 }}>
                  {factor.description}
                </Text>
              )}

              <div style={{ marginBottom: 12 }}>
                <Text type="secondary" style={{ fontSize: 12 }}>公式：</Text>
                <div style={{
                  fontSize: 12,
                  marginTop: 4,
                  padding: 8,
                  backgroundColor: '#1a1a1a',
                  borderRadius: 4,
                  fontFamily: 'monospace',
                  wordBreak: 'break-all',
                  color: '#e8e8e8',
                }}>
                  {factor.formula}
                </div>
              </div>

              {factor.validation_result && (
                <Space wrap>
                  <Tag>IC: {factor.validation_result.ic_mean?.toFixed(4)}</Tag>
                  <Tag>IR: {factor.validation_result.ir?.toFixed(2)}</Tag>
                  <Tag>评级: {getRatingStars(factor.validation_result.rating)}</Tag>
                </Space>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
