import { Routes, Route } from 'react-router-dom';
import MainLayout from './components/Layout/MainLayout';
import Home from './pages/Home';
import DataManage from './pages/DataManage';
import FactorList from './pages/FactorList';
import FactorLab from './pages/FactorLab';
import FactorCompare from './pages/FactorCompare';
import BacktestRun from './pages/BacktestRun';
import BacktestResult from './pages/BacktestResult';

function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/data" element={<DataManage />} />
        <Route path="/factors" element={<FactorList />} />
        <Route path="/factor-lab" element={<FactorLab />} />
        <Route path="/factor-lab/:id" element={<FactorLab />} />
        <Route path="/factor-compare" element={<FactorCompare />} />
        <Route path="/backtest" element={<BacktestRun />} />
        <Route path="/backtest/:id" element={<BacktestResult />} />
      </Route>
    </Routes>
  );
}

export default App;
