import { useState, useEffect } from 'react';
import { Card, Form, Select, DatePicker, Button, Typography, message, InputNumber } from 'antd';
import { useNavigate, useSearchParams } from 'react-router-dom';
import dayjs from 'dayjs';
import { factorApi, backtestApi } from '../../services/api';
import type { Factor } from '../../types';

const { Title } = Typography;

export default function BacktestRun() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [form] = Form.useForm();
  const [factors, setFactors] = useState<Factor[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    factorApi.list().then(setFactors).catch(() => {});

    // 如果URL带了factorId参数，自动选中
    const factorId = searchParams.get('factorId');
    if (factorId) {
      form.setFieldValue('factor_id', Number(factorId));
    }
  }, [searchParams, form]);

  const handleSubmit = async (values: any) => {
    setLoading(true);
    try {
      const result = await backtestApi.run({
        factor_id: values.factor_id,
        stock_pool: values.stock_pool || 'all_a',
        start_date: values.dateRange[0].format('YYYY-MM-DD'),
        end_date: values.dateRange[1].format('YYYY-MM-DD'),
        initial_capital: values.initial_capital || 100000,
        rebalance_freq: values.rebalance_freq || 'monthly',
        select_method: values.select_method || 'top_n',
        top_n: values.top_n || 10,
        trade_rules: {
          commission_rate: values.commission_rate || 0.0003,
          slippage: values.slippage || 0.001,
          stamp_tax_rate: values.stamp_tax_rate || 0.0005,
          position_sizing: values.position_sizing || 'equal_weight',
          max_positions: values.top_n || 10,
        },
      });
      message.success('回测已启动');
      navigate(`/backtest/${result.backtest_id}`);
    } catch {
      // error handled by interceptor
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 700 }}>
      <Title level={2}>模拟回测</Title>

      <Card>
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
          initialValues={{
            dateRange: [dayjs().subtract(5, 'year'), dayjs()],
            initial_capital: 100000,
            rebalance_freq: 'monthly',
            select_method: 'top_n',
            top_n: 10,
            stock_pool: 'all_a',
            position_sizing: 'equal_weight',
          }}
        >
          <Form.Item
            name="factor_id"
            label="选择因子"
            rules={[{ required: true, message: '请选择因子' }]}
          >
            <Select
              placeholder="选择要回测的因子"
              options={factors
                .filter(f => f.status === 'validated')
                .map((f) => ({
                  label: `${f.name} (${f.formula.substring(0, 30)}...)`,
                  value: f.id,
                }))}
            />
          </Form.Item>

          <Form.Item
            name="dateRange"
            label="回测时间区间"
            rules={[{ required: true, message: '请选择时间区间' }]}
          >
            <DatePicker.RangePicker style={{ width: '100%' }} />
          </Form.Item>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
            <Form.Item name="stock_pool" label="股票池">
              <Select options={[
                { label: '全A股', value: 'all_a' },
                { label: '沪深300', value: 'sh300' },
                { label: '中证500', value: 'zz500' },
              ]} />
            </Form.Item>

            <Form.Item name="rebalance_freq" label="调仓周期">
              <Select options={[
                { label: '每日', value: 'daily' },
                { label: '每周', value: 'weekly' },
                { label: '每月', value: 'monthly' },
              ]} />
            </Form.Item>

            <Form.Item name="select_method" label="选股方法">
              <Select options={[
                { label: '因子值最高（做多）', value: 'top_n' },
                { label: '因子值最低（做空）', value: 'bottom_n' },
              ]} />
            </Form.Item>

            <Form.Item name="top_n" label="选股数量">
              <InputNumber min={1} max={50} style={{ width: '100%' }} />
            </Form.Item>

            <Form.Item name="initial_capital" label="初始资金（元）">
              <InputNumber min={10000} max={10000000} style={{ width: '100%' }} />
            </Form.Item>

            <Form.Item name="position_sizing" label="仓位策略">
              <Select options={[
                { label: '等权分配', value: 'equal_weight' },
                { label: '等额分配', value: 'equal_amount' },
              ]} />
            </Form.Item>
          </div>

          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} size="large" block>
              开始回测
            </Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
}
