"""
回测API
"""
import json
from typing import List
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Backtest, Trade, DailySnapshot
from app.schemas.backtest import (
    BacktestRequest, BacktestStatus, BacktestResult,
    TradeRecord, EquityCurvePoint, BacktestMetrics
)
from app.services.backtest_engine import BacktestEngine

router = APIRouter()
backtest_engine = BacktestEngine()


@router.post("/run", response_model=BacktestStatus, summary="执行模拟回测")
async def run_backtest(
    request: BacktestRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    执行模拟回测
    """
    config = request.config

    # 创建回测记录
    backtest = Backtest(
        factor_id=config.factor_id,
        config=config.model_dump_json(),
        status="pending"
    )
    db.add(backtest)
    db.commit()
    db.refresh(backtest)

    background_tasks.add_task(
        backtest_engine.run_backtest,
        backtest_id=backtest.id,
        config=config
    )

    return BacktestStatus(
        backtest_id=backtest.id,
        status="pending",
        progress=0
    )


@router.get("/{backtest_id}/status", response_model=BacktestStatus, summary="查询回测进度")
async def get_backtest_status(backtest_id: int, db: Session = Depends(get_db)):
    """
    查询回测进度
    """
    backtest = db.query(Backtest).filter(Backtest.id == backtest_id).first()
    if not backtest:
        raise HTTPException(status_code=404, detail="回测不存在")

    return BacktestStatus(
        backtest_id=backtest.id,
        status=backtest.status,
        progress=backtest.progress
    )


@router.get("/{backtest_id}/result", response_model=BacktestResult, summary="回测结果")
async def get_backtest_result(backtest_id: int, db: Session = Depends(get_db)):
    """
    获取回测结果
    """
    backtest = db.query(Backtest).filter(Backtest.id == backtest_id).first()
    if not backtest:
        raise HTTPException(status_code=404, detail="回测不存在")

    if backtest.status != "completed":
        raise HTTPException(status_code=400, detail="回测尚未完成")

    result = json.loads(backtest.result)
    config = json.loads(backtest.config)

    return BacktestResult(
        backtest_id=backtest.id,
        config=config,
        metrics=BacktestMetrics(**result),
        status=backtest.status
    )


@router.get("/{backtest_id}/trades", response_model=List[TradeRecord], summary="交易明细")
async def get_trades(backtest_id: int, db: Session = Depends(get_db)):
    """
    获取交易明细
    """
    trades = db.query(Trade).filter(
        Trade.backtest_id == backtest_id
    ).order_by(Trade.trade_date).all()
    return trades


@router.get("/{backtest_id}/equity-curve", response_model=List[EquityCurvePoint], summary="收益曲线")
async def get_equity_curve(backtest_id: int, db: Session = Depends(get_db)):
    """
    获取收益曲线数据
    """
    snapshots = db.query(DailySnapshot).filter(
        DailySnapshot.backtest_id == backtest_id
    ).order_by(DailySnapshot.date).all()

    return [
        EquityCurvePoint(
            date=s.date,
            total_assets=s.total_assets,
            daily_return=s.daily_return,
            cum_return=s.cum_return,
            benchmark_return=s.benchmark_return
        )
        for s in snapshots
    ]
