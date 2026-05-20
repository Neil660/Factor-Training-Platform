import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Card, Button, Space, Input, Select, Form, DatePicker,
  message, Spin, Tabs, Tag, Modal
} from 'antd';
import {
  SaveOutlined, PlayCircleOutlined, ExperimentOutlined,
  CheckCircleOutlined, WarningOutlined
} from '@ant-design/icons';
import { factorApi, analysisApi } from '../../services/api';
import FactorEditor from '../../components/FactorEditor';
import ICChart from '../../components/ICChart';
import QuantileChart from '../../components/QuantileChart';
import type { Factor, FactorTemplate, AnalysisResult, FormulaValidation } from '../../types';

const { RangePicker } = DatePicker;

export default function FactorLab() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [form] = Form.useForm();

  const [factor, setFactor] = useState<Factor | null>(null);
  const [formula, setFormula] = useState('');
  const [formulaValidation, setFormulaValidation] = useState<FormulaValidation | null>(null);
  const [templates, setTemplates] = useState<FactorTemplate[]>([]);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [saving, setSaving] = useState(false);

  // 加载因子详情
  useEffect(() => {
    if (id) {
      loadFactor(parseInt(id));
    }
    loadTemplates();
  }, [id]);

  const loadFactor = async (factorId: number) => {
    try {
      const data = await factorApi.get(factorId);
      setFactor(data);
      setFormula(data.formula);
      form.setFieldsValue({
        name: data.name,
        description: data.description,
      });

      // 加载验证结果
      if (data.status === 'validated') {
        const result = await analysisApi.result(factorId);
        setAnalysisResult(result);
      }
    } catch (error) {
      message.error('加载因子失败');
    }
  };

  const loadTemplates = async () => {
    try {
      const data = await factorApi.templates();
      setTemplates(data);
    } catch (error) {
      console.error('Failed to load templates:', error);
    }
  };

  // 校验公式
  const handleValidateFormula = async () => {
    if (!formula.trim()) {
      message.warning('请输入公式');
      return;
    }
    try {
      const result = await factorApi.validateFormula(formula);
      setFormulaValidation(result);
      if (result.valid) {
        message.success('公式语法正确');
      } else {
        message.error(`公式错误: ${result.error_message}`);
      }
    } catch (error) {
      message.error('校验公式失败');
    }
  };

  // 保存因子
  const handleSave = async () => {
    try {
      const values = await form.validateFields();
      setSaving(true);

      if (factor) {
        // 更新
        await factorApi.update(factor.id, {
          name: values.name,
          description: values.description,
          formula: formula,
        });
        message.success('因子更新成功');
      } else {
        // 创建
        const newFactor = await factorApi.create({
          name: values.name,
          description: values.description,
          formula: formula,
        });
        message.success('因子创建成功');
        navigate(`/factor-lab/${newFactor.id}`);
      }
    } catch (error) {
      message.error('保存因子失败');
    } finally {
      setSaving(false);
    }
  };

  // 执行验证
  const handleRunAnalysis = async () => {
    if (!factor) {
      message.warning('请先保存因子');
      return;
    }

    setAnalyzing(true);
    try {
      const params = form.getFieldsValue();
      const dateRange = params.dateRange;

      await analysisApi.run({
        factor_id: factor.id,
        start_date: dateRange?.[0]?.format('YYYY-MM-DD') || '2020-01-01',
        end_date: dateRange?.[1]?.format('YYYY-MM-DD') || '2024-12-31',
        stock_pool: params.stock_pool || 'all_a',
        n_quantiles: params.n_quantiles || 5,
        rebalance_freq: params.rebalance_freq || 'monthly',
      });

      message.success('因子验证已启动');

      // 轮询状态
      const timer = setInterval(async () => {
        try {
          const status = await analysisApi.status(factor.id);
          if (status.status === 'completed') {
            clearInterval(timer);
            const result = await analysisApi.result(factor.id);
            setAnalysisResult(result);
            setAnalyzing(false);
            message.success('因子验证完成');
          } else if (status.status === 'failed') {
            clearInterval(timer);
            setAnalyzing(false);
            message.error('因子验证失败');
          }
        } catch (error) {
          clearInterval(timer);
          setAnalyzing(false);
        }
      }, 2000);
    } catch (error) {
      setAnalyzing(false);
      message.error('启动验证失败');
    }
  };

  // 使用模板
  const handleUseTemplate = (template: FactorTemplate) => {
    setFormula(template.formula);
    form.setFieldsValue({
      name: template.name,
      description: template.description,
    });
  };

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>
        <ExperimentOutlined /> 因子实验室
      </h2>

      <div style={{ display: 'flex', gap: 24 }}>
        {/* 左侧：因子编辑 */}
        <div style={{ flex: 1 }}>
          <Card title="因子配置" style={{ marginBottom: 24 }}>
            <Form form={form} layout="vertical">
              <Form.Item name="name" label="因子名称" rules={[{ required: true }]}>
                <Input placeholder="输入因子名称" />
              </Form.Item>
              <Form.Item name="description" label="因子描述">
                <Input.TextArea rows={2} placeholder="输入因子描述（可选）" />
              </Form.Item>
            </Form>
          </Card>

          <Card title="因子公式" style={{ marginBottom: 24 }}>
            <FactorEditor
              value={formula}
              onChange={setFormula}
              onValidate={handleValidateFormula}
              validation={formulaValidation}
            />

            <div style={{ marginTop: 16 }}>
              <Space>
                <Button onClick={handleValidateFormula}>校验公式</Button>
                {formulaValidation?.valid && (
                  <Tag icon={<CheckCircleOutlined />} color="success">语法正确</Tag>
                )}
                {formulaValidation && !formulaValidation.valid && (
                  <Tag icon={<WarningOutlined />} color="error">语法错误</Tag>
                )}
              </Space>
            </div>

            {formulaValidation?.parsed_variables && (
              <div style={{ marginTop: 8 }}>
                <span>使用的变量: </span>
                {formulaValidation.parsed_variables.map(v => (
                  <Tag key={v}>{v}</Tag>
                ))}
              </div>
            )}
          </Card>

          <Card title="验证参数" style={{ marginBottom: 24 }}>
            <Form form={form} layout="vertical">
              <Form.Item name="dateRange" label="验证区间">
                <RangePicker style={{ width: '100%' }} />
              </Form.Item>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
                <Form.Item name="rebalance_freq" label="调仓周期" initialValue="monthly">
                  <Select options={[
                    { label: '每日', value: 'daily' },
                    { label: '每周', value: 'weekly' },
                    { label: '每月', value: 'monthly' },
                  ]} />
                </Form.Item>
                <Form.Item name="n_quantiles" label="分组数量" initialValue={5}>
                  <Select options={[
                    { label: '3组', value: 3 },
                    { label: '5组', value: 5 },
                    { label: '10组', value: 10 },
                  ]} />
                </Form.Item>
                <Form.Item name="stock_pool" label="股票池" initialValue="all_a">
                  <Select options={[
                    { label: '全A股', value: 'all_a' },
                    { label: '沪深300', value: 'sh300' },
                    { label: '中证500', value: 'zz500' },
                  ]} />
                </Form.Item>
              </div>
            </Form>

            <Space>
              <Button
                type="primary"
                icon={<SaveOutlined />}
                onClick={handleSave}
                loading={saving}
              >
                保存因子
              </Button>
              <Button
                type="primary"
                icon={<PlayCircleOutlined />}
                onClick={handleRunAnalysis}
                loading={analyzing}
                disabled={!factor}
              >
                开始验证
              </Button>
            </Space>
          </Card>
        </div>

        {/* 右侧：模板和结果 */}
        <div style={{ width: 400 }}>
          <Card title="预设模板" style={{ marginBottom: 24 }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              {templates.map((template, index) => (
                <Tag
                  key={index}
                  color="blue"
                  style={{ cursor: 'pointer' }}
                  onClick={() => handleUseTemplate(template)}
                >
                  {template.name}
                </Tag>
              ))}
            </div>
          </Card>

          {analysisResult && (
            <Card title="验证结果">
              <div style={{ marginBottom: 16 }}>
                <div style={{ fontSize: 24, fontWeight: 'bold' }}>
                  {'⭐'.repeat(analysisResult.rating)} ({analysisResult.rating}星)
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                <div>IC均值: {analysisResult.ic_mean?.toFixed(4)}</div>
                <div>IR: {analysisResult.ir?.toFixed(4)}</div>
                <div>IC&gt;0占比: {(analysisResult.ic_positive_rate * 100)?.toFixed(1)}%</div>
                <div>多空年化: {(analysisResult.long_short_annual * 100)?.toFixed(1)}%</div>
                <div>单调性: {analysisResult.monotonicity ? '✅ 是' : '❌ 否'}</div>
                <div>换手率: {(analysisResult.turnover_rate * 100)?.toFixed(1)}%</div>
              </div>

              {analysisResult.in_out_sample?.overfitting_warning && (
                <div style={{ marginTop: 16, color: '#faad14' }}>
                  ⚠️ {analysisResult.in_out_sample.warning_message}
                </div>
              )}
            </Card>
          )}
        </div>
      </div>

      {/* IC图表和分层收益图 */}
      {analysisResult && (
        <div style={{ marginTop: 24 }}>
          <Tabs items={[
            {
              key: 'ic',
              label: 'IC时序图',
              children: <ICChart data={analysisResult.ic_series} />,
            },
            {
              key: 'quantile',
              label: '分层收益图',
              children: <QuantileChart data={analysisResult.quantile_returns} />,
            },
          ]} />
        </div>
      )}
    </div>
  );
}
