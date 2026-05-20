import { useState, useEffect } from 'react';
import { Card, Button, Space, Statistic, Row, Col, Table, message, Spin, Select } from 'antd';
import {
  SyncOutlined,
  DatabaseOutlined,
  CalendarOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons';
import { dataApi } from '../../services/api';
import type { DataOverview, SyncStatus } from '../../types';

const YEAR_OPTIONS = [
  { label: '近1年', value: 1 },
  { label: '近2年', value: 2 },
  { label: '近3年', value: 3 },
  { label: '近5年', value: 5 },
];

export default function DataManage() {
  const [overview, setOverview] = useState<DataOverview | null>(null);
  const [syncStatus, setSyncStatus] = useState<SyncStatus | null>(null);
  const [loading, setLoading] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [selectedYears, setSelectedYears] = useState(5);

  // 加载数据概览
  const loadOverview = async () => {
    setLoading(true);
    try {
      const [overviewData, statusData] = await Promise.all([
        dataApi.overview(),
        dataApi.status(),
      ]);
      setOverview(overviewData);
      setSyncStatus(statusData);
    } catch (error) {
      console.error('Failed to load overview:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOverview();
  }, []);

  // 触发增量更新
  const handleUpdate = async () => {
    setSyncing(true);
    try {
      await dataApi.update();
      message.success('增量更新已启动');
      // 轮询状态
      pollStatus();
    } catch (error) {
      message.error('启动增量更新失败');
    } finally {
      setSyncing(false);
    }
  };

  // 触发数据初始化
  const handleInit = async (force: boolean = false) => {
    setSyncing(true);
    try {
      await dataApi.init(force, selectedYears);
      message.success(`数据初始化已启动（近${selectedYears}年）`);
      pollStatus();
    } catch (error) {
      message.error('启动数据初始化失败');
    } finally {
      setSyncing(false);
    }
  };

  // 轮询同步状态
  const pollStatus = () => {
    const timer = setInterval(async () => {
      try {
        const status = await dataApi.status();
        setSyncStatus(status);
        if (status.status === 'completed' || status.status === 'failed') {
          clearInterval(timer);
          loadOverview();
          if (status.status === 'completed') {
            message.success('数据同步完成');
          } else {
            message.error(`数据同步失败: ${status.error_message}`);
          }
        }
      } catch (error) {
        clearInterval(timer);
      }
    }, 2000);
  };

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>数据管理</h2>

      <Spin spinning={loading}>
        {/* 数据概览 */}
        <Card title="数据概览" style={{ marginBottom: 24 }}>
          <Row gutter={[24, 24]}>
            <Col span={6}>
              <Statistic
                title="股票总数"
                value={overview?.stock_count || 0}
                prefix={<DatabaseOutlined />}
              />
            </Col>
            <Col span={6}>
              <Statistic
                title="K线记录数"
                value={overview?.kline_count || 0}
              />
            </Col>
            <Col span={6}>
              <Statistic
                title="数据日期范围"
                value={overview?.date_range ? `${overview.date_range[0]} ~ ${overview.date_range[1]}` : '暂无数据'}
                prefix={<CalendarOutlined />}
              />
            </Col>
            <Col span={6}>
              <Statistic
                title="数据库大小"
                value={overview?.db_size_mb || 0}
                suffix="MB"
              />
            </Col>
          </Row>

          <div style={{ marginTop: 24 }}>
            <Space>
              <Button
                type="primary"
                icon={<SyncOutlined />}
                onClick={handleUpdate}
                loading={syncing}
                disabled={syncStatus?.status === 'running'}
              >
                增量更新
              </Button>
              <Select
                value={selectedYears}
                onChange={setSelectedYears}
                options={YEAR_OPTIONS}
                style={{ width: 100 }}
                disabled={syncStatus?.status === 'running'}
              />
              <Button
                onClick={() => handleInit(false)}
                loading={syncing}
                disabled={syncStatus?.status === 'running'}
              >
                初始化数据
              </Button>
              <Button
                danger
                onClick={() => handleInit(true)}
                loading={syncing}
                disabled={syncStatus?.status === 'running'}
              >
                强制重新下载
              </Button>
            </Space>
          </div>
        </Card>

        {/* 同步状态 */}
        <Card title="同步状态">
          {syncStatus ? (
            <div>
              <p>状态: {syncStatus.status === 'never' ? '未初始化' :
                syncStatus.status === 'running' ? '同步中' :
                syncStatus.status === 'completed' ? '已完成' : '失败'}</p>
              {syncStatus.status === 'running' && (
                <div>
                  <p>进度: {syncStatus.synced_stocks} / {syncStatus.total_stocks}</p>
                  <p>进度百分比: {syncStatus.progress.toFixed(1)}%</p>
                </div>
              )}
              {syncStatus.last_stock && (
                <p>最后处理: {syncStatus.last_stock}</p>
              )}
              {syncStatus.error_message && (
                <p style={{ color: '#ff4d4f' }}>错误: {syncStatus.error_message}</p>
              )}
              {syncStatus.end_time && (
                <p>完成时间: {new Date(syncStatus.end_time).toLocaleString()}</p>
              )}
            </div>
          ) : (
            <p>暂无同步记录</p>
          )}
        </Card>
      </Spin>
    </div>
  );
}
