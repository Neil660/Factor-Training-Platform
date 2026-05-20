"""
因子分析API
"""
import json
from typing import List, Dict, Any
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Factor, FactorAnalysis
from app.schemas.analysis import (
    AnalysisRequest, AnalysisResult, AnalysisStatus,
    FactorCompareRequest, FactorCompareResult
)
from app.services.factor_analysis import FactorAnalysisService

router = APIRouter()
analysis_service = FactorAnalysisService()


@router.post("/run", response_model=AnalysisStatus, summary="执行因子验证")
async def run_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    执行因子验证（IC/IR + 分层回测 + 样本内外对比）
    """
    factor = db.query(Factor).filter(Factor.id == request.factor_id).first()
    if not factor:
        raise HTTPException(status_code=404, detail="因子不存在")

    background_tasks.add_task(
        analysis_service.run_analysis,
        factor_id=request.factor_id,
        start_date=request.start_date,
        end_date=request.end_date,
        stock_pool=request.stock_pool,
        n_quantiles=request.n_quantiles,
        rebalance_freq=request.rebalance_freq
    )

    return AnalysisStatus(
        factor_id=request.factor_id,
        status="running",
        progress=0
    )


@router.get("/{factor_id}/status", response_model=AnalysisStatus, summary="查询验证进度")
async def get_analysis_status(factor_id: int, db: Session = Depends(get_db)):
    """
    查询因子验证进度
    """
    factor = db.query(Factor).filter(Factor.id == factor_id).first()
    if not factor:
        raise HTTPException(status_code=404, detail="因子不存在")

    status = "pending"
    progress = 0
    if factor.validation_result:
        result = json.loads(factor.validation_result)
        status = result.get("status", "completed")
        progress = 100 if status == "completed" else 0

    return AnalysisStatus(
        factor_id=factor_id,
        status=status,
        progress=progress
    )


@router.get("/{factor_id}/result", response_model=AnalysisResult, summary="获取验证结果")
async def get_analysis_result(factor_id: int, db: Session = Depends(get_db)):
    """
    获取因子验证结果
    """
    factor = db.query(Factor).filter(Factor.id == factor_id).first()
    if not factor:
        raise HTTPException(status_code=404, detail="因子不存在")

    if not factor.validation_result:
        raise HTTPException(status_code=400, detail="因子尚未验证")

    result = json.loads(factor.validation_result)
    return AnalysisResult(**result)


@router.get("/{factor_id}/ic-series", summary="IC时序数据")
async def get_ic_series(factor_id: int, db: Session = Depends(get_db)):
    """
    获取IC时序数据（用于绘图）
    """
    analysis = db.query(FactorAnalysis).filter(
        FactorAnalysis.factor_id == factor_id,
        FactorAnalysis.analysis_type == "ic_series"
    ).order_by(FactorAnalysis.created_at.desc()).first()

    if not analysis:
        raise HTTPException(status_code=404, detail="IC数据不存在")

    return json.loads(analysis.data)


@router.get("/{factor_id}/quantile-returns", summary="分层收益数据")
async def get_quantile_returns(factor_id: int, db: Session = Depends(get_db)):
    """
    获取分层收益数据（用于绘图）
    """
    analysis = db.query(FactorAnalysis).filter(
        FactorAnalysis.factor_id == factor_id,
        FactorAnalysis.analysis_type == "quantile_returns"
    ).order_by(FactorAnalysis.created_at.desc()).first()

    if not analysis:
        raise HTTPException(status_code=404, detail="分层收益数据不存在")

    return json.loads(analysis.data)


@router.post("/compare", response_model=FactorCompareResult, summary="多因子对比")
async def compare_factors(request: FactorCompareRequest, db: Session = Depends(get_db)):
    """
    多因子横向对比
    """
    factors = db.query(Factor).filter(Factor.id.in_(request.factor_ids)).all()
    if not factors:
        raise HTTPException(status_code=404, detail="因子不存在")

    results = []
    for factor in factors:
        if factor.validation_result:
            result = json.loads(factor.validation_result)
            results.append({
                "factor_id": factor.id,
                "factor_name": factor.name,
                "formula": factor.formula,
                **result
            })

    return FactorCompareResult(factors=results)
