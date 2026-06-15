"""
数据驾驶舱统计接口
提供项目维度的可视化数据
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.response import ApiResponse
from app.models.user import User
from app.models.project import Project, ProjectMember, KanbanBoard
from app.models.task import Task, TaskLog

router = APIRouter()


@router.get("/project/{project_id}/overview", response_model=ApiResponse, summary="项目进度概览")
async def project_overview(project_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """项目完成率、各状态任务分布、成员工作量"""
    # 任务总数 & 各状态计数
    total_q = select(func.count(Task.id)).where(Task.project_id == project_id)
    total = (await db.execute(total_q)).scalar() or 0

    status_counts = {}
    for status in ["todo", "in_progress", "in_review", "done"]:
        q = select(func.count(Task.id)).where(Task.project_id == project_id, Task.status == status)
        status_counts[status] = (await db.execute(q)).scalar() or 0

    # 完成率
    completion_rate = round(status_counts["done"] / total * 100, 1) if total > 0 else 0

    # 逾期任务数
    overdue_q = select(func.count(Task.id)).where(
        Task.project_id == project_id,
        Task.due_date < datetime.utcnow(),
        Task.is_completed == False,
    )
    overdue = (await db.execute(overdue_q)).scalar() or 0

    return ApiResponse.ok(data={
        "total_tasks": total,
        "completion_rate": completion_rate,
        "overdue": overdue,
        "status_distribution": status_counts,
    })


@router.get("/project/{project_id}/trend", response_model=ApiResponse, summary="任务完成趋势")
async def task_trend(project_id: int, days: int = 14, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """近N天每日完成任务数量趋势"""
    end = datetime.utcnow()
    start = end - timedelta(days=days)
    trend = []

    # 按天统计已完成任务
    for i in range(days):
        day_start = start + timedelta(days=i)
        day_end = day_start + timedelta(days=1)
        q = select(func.count(Task.id)).where(
            Task.project_id == project_id,
            Task.is_completed == True,
            Task.update_time >= day_start,
            Task.update_time < day_end,
        )
        count = (await db.execute(q)).scalar() or 0
        trend.append({
            "date": day_start.strftime("%m-%d"),
            "completed": count,
        })

    return ApiResponse.ok(data={"trend": trend})


@router.get("/project/{project_id}/member-workload", response_model=ApiResponse, summary="成员工作量统计")
async def member_workload(project_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """项目成员任务数量分布"""
    # 按负责人分组统计
    q = (
        select(Task.assignee_id, func.count(Task.id).label("count"))
        .where(Task.project_id == project_id, Task.assignee_id.isnot(None))
        .group_by(Task.assignee_id)
    )
    result = await db.execute(q)
    workload = []
    for row in result:
        # 获取用户名
        user_q = select(User.username).where(User.id == row[0])
        username = (await db.execute(user_q)).scalar() or f"用户{row[0]}"
        workload.append({"user_id": row[0], "username": username, "task_count": row[1]})

    # 获取无负责人的任务数
    unassigned_q = select(func.count(Task.id)).where(Task.project_id == project_id, Task.assignee_id.is_(None))
    unassigned = (await db.execute(unassigned_q)).scalar() or 0
    if unassigned > 0:
        workload.append({"user_id": 0, "username": "未分配", "task_count": unassigned})

    return ApiResponse.ok(data={"workload": workload})


@router.get("/project/{project_id}/burndown", response_model=ApiResponse, summary="敏捷燃尽图数据")
async def burndown(project_id: int, days: int = 14, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """燃尽图：剩余任务数 vs 理想线"""
    end = datetime.utcnow()
    start = end - timedelta(days=days)

    total_q = select(func.count(Task.id)).where(Task.project_id == project_id)
    total = (await db.execute(total_q)).scalar() or 1

    burndown_data = []
    for i in range(days + 1):
        day = start + timedelta(days=i)
        if i == 0:
            # 起始点 = 总任务数
            remaining = total
        else:
            # 当天结束时未完成的任务数
            remaining_q = select(func.count(Task.id)).where(
                Task.project_id == project_id,
                Task.is_completed == False,
                Task.create_time <= day,
            )
            remaining = (await db.execute(remaining_q)).scalar() or 0

        # 理想线：均匀递减
        ideal = int(total * (1 - i / days)) if days > 0 else 0

        burndown_data.append({
            "date": day.strftime("%m-%d"),
            "remaining": remaining,
            "ideal": ideal,
        })

    return ApiResponse.ok(data={"burndown": burndown_data, "total": total})
