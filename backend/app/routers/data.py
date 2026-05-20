"""
数据管理API
"""
from fastapi import APIRouter, BackgroundTasks, HTTPException
from app.schemas.data import SyncStatusResponse, DataOverview, SyncRequest
from app.services.data_sync import DataSyncService

router = APIRouter()


@router.post("/init", summary="触发数据初始化")
async def init_data(background_tasks: BackgroundTasks, request: SyncRequest = SyncRequest()):
    """
    触发全A股数据初始化（后台执行）
    - force=True: 强制重新下载
    - force=False: 断点续传
    - years=1/2/3/5: 数据年数
    """
    # 检查是否有正在运行的同步任务
    sync_service = DataSyncService()
    status = sync_service.get_status()
    if status['status'] == 'running':
        raise HTTPException(status_code=409, detail="数据同步正在进行中，请等待完成")

    background_tasks.add_task(sync_service.init_data, force=request.force, years=request.years)
    return {"message": "数据初始化已启动", "force": request.force, "years": request.years}


@router.post("/update", summary="触发增量更新")
async def update_data(background_tasks: BackgroundTasks):
    """
    触发每日增量更新（后台执行）
    """
    # 检查是否有正在运行的同步任务
    sync_service = DataSyncService()
    status = sync_service.get_status()
    if status['status'] == 'running':
        raise HTTPException(status_code=409, detail="数据同步正在进行中，请等待完成")

    background_tasks.add_task(sync_service.daily_update)
    return {"message": "增量更新已启动"}


@router.get("/status", response_model=SyncStatusResponse, summary="查询同步状态")
async def get_sync_status():
    """
    查询当前数据同步状态
    """
    sync_service = DataSyncService()
    return sync_service.get_status()


@router.get("/overview", response_model=DataOverview, summary="数据概览")
async def get_data_overview():
    """
    获取数据概览信息：
    - 股票总数
    - K线记录数
    - 数据日期范围
    - 数据库大小
    - 最后更新时间
    """
    sync_service = DataSyncService()
    return sync_service.get_overview()
