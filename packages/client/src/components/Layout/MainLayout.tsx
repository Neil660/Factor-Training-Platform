import { Layout, Menu } from 'antd';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import {
  HomeOutlined,
  DatabaseOutlined,
  ExperimentOutlined,
  BarChartOutlined,
  LineChartOutlined,
} from '@ant-design/icons';

const { Header, Content } = Layout;

const menuItems = [
  { key: '/', icon: <HomeOutlined />, label: '首页' },
  { key: '/data', icon: <DatabaseOutlined />, label: '数据管理' },
  { key: '/factors', icon: <ExperimentOutlined />, label: '因子列表' },
  { key: '/factor-lab', icon: <ExperimentOutlined />, label: '因子实验室' },
  { key: '/factor-compare', icon: <BarChartOutlined />, label: '因子对比' },
  { key: '/backtest', icon: <LineChartOutlined />, label: '模拟回测' },
];

export default function MainLayout() {
  const navigate = useNavigate();
  const location = useLocation();

  // 匹配当前路由到菜单key
  const selectedKey = menuItems.find(
    (item) => item.key !== '/' && location.pathname.startsWith(item.key)
  )?.key || '/';

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header
        style={{
          display: 'flex',
          alignItems: 'center',
          padding: '0 24px',
          background: '#1f1f1f',
          borderBottom: '1px solid #303030',
          position: 'sticky',
          top: 0,
          zIndex: 100,
        }}
      >
        <div
          style={{
            color: '#1677ff',
            fontSize: 18,
            fontWeight: 700,
            marginRight: 48,
            cursor: 'pointer',
            whiteSpace: 'nowrap',
          }}
          onClick={() => navigate('/')}
        >
          StockSelection
        </div>
        <Menu
          mode="horizontal"
          selectedKeys={[selectedKey]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ flex: 1, background: 'transparent', borderBottom: 'none' }}
        />
      </Header>
      <Content style={{ padding: '24px', maxWidth: 1400, margin: '0 auto', width: '100%' }}>
        <Outlet />
      </Content>
    </Layout>
  );
}
