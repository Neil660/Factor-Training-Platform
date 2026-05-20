"""
因子管理API
"""
import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Factor
from app.schemas.factor import (
    FactorCreate, FactorUpdate, FactorResponse,
    FactorTemplate, FormulaValidation, FactorParams
)
from app.utils.formula_parser import FormulaParser

router = APIRouter()


@router.get("/templates", response_model=List[FactorTemplate], summary="获取预设因子模板")
async def get_templates():
    """
    获取Alpha101经典因子模板
    """
    templates = [
        FactorTemplate(
            name="Alpha#1 动量反转",
            description="成交量变化的动量反转因子",
            formula="rank(ts_rank(sign(delta(log(volume), 1)), 5))",
            category="动量"
        ),
        FactorTemplate(
            name="Alpha#6 量价相关性",
            description="开盘价与成交量的负相关性",
            formula="-1 * ts_corr(open, volume, 10)",
            category="量价"
        ),
        FactorTemplate(
            name="Alpha#12 价格动量",
            description="成交量变化方向与价格变化的负向关系",
            formula="sign(delta(volume, 1)) * (-1 * delta(close, 1))",
            category="动量"
        ),
        FactorTemplate(
            name="Alpha#21 均值回归",
            description="基于均线和波动的均值回归因子",
            formula="if_else(ts_mean(close, 8) + ts_std(close, 8) < ts_mean(close, 2), -1, if_else(ts_mean(close, 2) < ts_mean(close, 8) - ts_std(close, 8), 1, -1 * delta(volume, 3)))",
            category="反转"
        ),
        FactorTemplate(
            name="Alpha#41 高低价动量",
            description="高低价几何均值与均线的偏离",
            formula="pow(high * low, 0.5) - ts_mean(close, 10)",
            category="动量"
        ),
        FactorTemplate(
            name="Alpha#53 价格位置",
            description="价格在N日高低区间内的相对位置",
            formula="(close - ts_min(low, 12)) / (ts_max(high, 12) - ts_min(low, 12) + 1e-8)",
            category="动量"
        ),
        FactorTemplate(
            name="低PE高ROE",
            description="结合估值和盈利能力的复合因子",
            formula="rank(1/pe) * 0.5 + rank(roe) * 0.5",
            category="估值"
        ),
        FactorTemplate(
            name="放量突破MA20",
            description="价格突破20日均线且放量",
            formula="if_else(close > ts_mean(close, 20), volume / ts_mean(volume, 20), 0)",
            category="量价"
        ),
    ]
    return templates


@router.post("/validate-formula", response_model=FormulaValidation, summary="校验公式语法")
async def validate_formula(formula: str):
    """
    校验因子公式语法（不执行）
    """
    parser = FormulaParser()
    try:
        result = parser.validate(formula)
        return FormulaValidation(
            valid=True,
            parsed_variables=result["variables"],
            parsed_operators=result["operators"]
        )
    except Exception as e:
        return FormulaValidation(
            valid=False,
            error_message=str(e)
        )


@router.post("", response_model=FactorResponse, summary="创建因子")
async def create_factor(data: FactorCreate, db: Session = Depends(get_db)):
    """
    创建新因子
    """
    # 校验公式语法
    parser = FormulaParser()
    try:
        parser.validate(data.formula)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"公式语法错误: {str(e)}")

    # 检查名称唯一性
    existing = db.query(Factor).filter(Factor.name == data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="因子名称已存在")

    factor = Factor(
        name=data.name,
        description=data.description,
        formula=data.formula,
        params=data.params.model_dump_json()
    )
    db.add(factor)
    db.commit()
    db.refresh(factor)
    return _parse_factor(factor)


@router.get("", response_model=List[FactorResponse], summary="因子列表")
async def list_factors(db: Session = Depends(get_db)):
    """
    获取所有因子列表
    """
    factors = db.query(Factor).order_by(Factor.updated_at.desc()).all()
    return [_parse_factor(f) for f in factors]


@router.get("/{factor_id}", response_model=FactorResponse, summary="因子详情")
async def get_factor(factor_id: int, db: Session = Depends(get_db)):
    """
    获取因子详情
    """
    factor = db.query(Factor).filter(Factor.id == factor_id).first()
    if not factor:
        raise HTTPException(status_code=404, detail="因子不存在")
    return _parse_factor(factor)


@router.put("/{factor_id}", response_model=FactorResponse, summary="更新因子")
async def update_factor(factor_id: int, data: FactorUpdate, db: Session = Depends(get_db)):
    """
    更新因子
    """
    factor = db.query(Factor).filter(Factor.id == factor_id).first()
    if not factor:
        raise HTTPException(status_code=404, detail="因子不存在")

    if data.formula:
        parser = FormulaParser()
        try:
            parser.validate(data.formula)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"公式语法错误: {str(e)}")

    if data.name is not None:
        factor.name = data.name
    if data.description is not None:
        factor.description = data.description
    if data.formula is not None:
        factor.formula = data.formula
    if data.params is not None:
        factor.params = data.params.model_dump_json()

    db.commit()
    db.refresh(factor)
    return _parse_factor(factor)


@router.delete("/{factor_id}", summary="删除因子")
async def delete_factor(factor_id: int, db: Session = Depends(get_db)):
    """
    删除因子
    """
    factor = db.query(Factor).filter(Factor.id == factor_id).first()
    if not factor:
        raise HTTPException(status_code=404, detail="因子不存在")

    db.delete(factor)
    db.commit()
    return {"message": "删除成功"}


@router.post("/{factor_id}/clone", response_model=FactorResponse, summary="克隆因子")
async def clone_factor(factor_id: int, db: Session = Depends(get_db)):
    """
    克隆因子
    """
    factor = db.query(Factor).filter(Factor.id == factor_id).first()
    if not factor:
        raise HTTPException(status_code=404, detail="因子不存在")

    new_factor = Factor(
        name=f"{factor.name}_copy",
        description=factor.description,
        formula=factor.formula,
        params=factor.params,
        status="draft"
    )
    db.add(new_factor)
    db.commit()
    db.refresh(new_factor)
    return _parse_factor(new_factor)


def _parse_factor(factor: Factor) -> dict:
    """解析因子数据"""
    return {
        "id": factor.id,
        "name": factor.name,
        "description": factor.description,
        "formula": factor.formula,
        "params": json.loads(factor.params),
        "status": factor.status,
        "validation_result": json.loads(factor.validation_result) if factor.validation_result else None,
        "created_at": factor.created_at,
        "updated_at": factor.updated_at,
    }
