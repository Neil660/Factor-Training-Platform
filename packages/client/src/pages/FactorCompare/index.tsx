import { useState, useEffect } from 'react';
import { Card, Table, Select, Button, Space, message, Spin } from 'antd';
import { BarChartOutlined } from '@ant-design/icons';
import { factorApi, analysisApi } from '../../services/api';
import type { Factor, FactorCompareResult } from '../../types';

export default function FactorCompare() {
  const [factors, setFactors] = useState<Factor[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [compareResult, setCompareResult] = useState<FactorCompareResult | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadFactors();
  }, []);

  const loadFactors = async () => {
    try {
      const data = await factorApi.list();
      setFactors(data.filter(f => f.status === 'validated'));
    } catch (error) {
      message.error('加载因子列表失败');
    }
  };

  const handleCompare = async () => {
    if (selectedIds.length < 2) {
      message.warning('请选择至少2个因子进行对比');
      return;
    }

    setLoading(true);
    try {
      const result = await analysisApi.compare(
        selectedIds,
        '2020-01-01',
        '2024-12-31'
      );
      setCompareResult(result);
    } catch (error) {
      message.error('因子对比失败');
    } finally {
      setLoading(false);
    }
  };

  const columns = [
    {
      title: '因子名称',
      dataIndex: 'factor_name',
      key: 'factor_name',
    },
    {
      title: 'IC均值',
      dataIndex: 'ic_mean',
      key: 'ic_mean',
      render: (v: number) => v?.toFixed(4),
    },
    {
      title: 'IR',
      dataIndex: 'ir',
      key: 'ir',
      render: (v: number) => v?.toFixed(4),
    },
    {
      title: '多空年化',
      dataIndex: 'long_short_annual',
      key: 'long_short_annual',
      render: (v: number) => v ? `${(v * 100).toFixed(1)}%` : '-',
    },
    {
      title: '评级',
      dataIndex: 'rating',
      key: 'rating',
      render: (v: number) => v ? '⭐'.repeat(v) : '-',
    },
  ];

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>
        <BarChartOutlined /> 因子对比
      </h2>

      <Card title="选择因子" style={{ marginBottom: 24 }}>
        <Space>
          <Select
            mode="multiple"
            style={{ width: 400 }}
            placeholder="选择要对比的因子"
            value={selectedIds}
            onChange={setSelectedIds}
            options={factors.map(f => ({ label: f.name, value: f.id }))}
          />
          <Button
            type="primary"
            onClick={handleCompare}
            loading={loading}
            disabled={selectedIds.length < 2}
          >
            开始对比
          </Button>
        </Space>
      </Card>

      {compareResult && (
        <Card title="对比结果">
          <Table
            dataSource={compareResult.factors}
            columns={columns}
            rowKey="factor_id"
            pagination={false}
          />
        </Card>
      )}
    </div>
  );
}
