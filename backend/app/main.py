"""
StockSelection API - FastAPI入口
因子选股平台后端服务
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routers import data, stock, factor, analysis, backtest


# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="因子选股平台API - 支持公式化因子定义、IC/IR分析、分层回测、模拟交易",
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(data.router, prefix="/api/data", tags=["数据管理"])
app.include_router(stock.router, prefix="/api/stocks", tags=["股票查询"])
app.include_router(factor.router, prefix="/api/factors", tags=["因子管理"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["因子分析"])
app.include_router(backtest.router, prefix="/api/backtest", tags=["模拟回测"])


@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    print(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    init_db()


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
    }


@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
