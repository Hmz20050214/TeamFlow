"""
数据驾驶舱统计接口
提供项目维度的可视化数据
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
import json
import re
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.response import ApiResponse
from app.models.user import User
from app.models.project import Project, ProjectMember, KanbanBoard
from app.models.task import Task, TaskLog, TaskDependency

router = APIRouter()


def _enum_value(value):
    return value.value if hasattr(value, "value") else str(value).lower()


def _is_done(task: Task) -> bool:
    return bool(task.is_completed) or _enum_value(task.status) == "done"


def _parse_tags(raw) -> list[str]:
    if not raw:
        return []
    if isinstance(raw, list):
        return [str(tag).strip() for tag in raw if str(tag).strip()]
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
            if isinstance(data, list):
                return [str(tag).strip() for tag in data if str(tag).strip()]
        except json.JSONDecodeError:
            return [tag.strip() for tag in raw.split(",") if tag.strip()]
    return []


def _task_keywords(task: Task) -> set[str]:
    tags = set(tag.lower() for tag in _parse_tags(task.tags))
    text = f"{task.title or ''} {task.description or ''}".lower()
    words = set(re.findall(r"[a-zA-Z0-9_+#.-]{2,}", text))
    return tags | words


async def _load_tasks(db: AsyncSession, project_id: int) -> list[Task]:
    result = await db.execute(select(Task).where(Task.project_id == project_id))
    return list(result.scalars().all())


async def _load_members(db: AsyncSession, project_id: int) -> list[dict]:
    result = await db.execute(
        select(ProjectMember, User)
        .join(User, ProjectMember.user_id == User.id)
        .where(ProjectMember.project_id == project_id)
    )
    members = []
    for member, member_user in result.all():
        members.append({
            "user_id": member_user.id,
            "username": member_user.username,
            "email": member_user.email,
            "role": member.role.value if hasattr(member.role, "value") else str(member.role).lower(),
            "skill_tags": _parse_tags(member_user.skill_tags),
        })
    return members


async def _load_dependency_map(db: AsyncSession, tasks: list[Task]) -> dict[int, list[int]]:
    task_ids = [task.id for task in tasks]
    if not task_ids:
        return {}
    result = await db.execute(select(TaskDependency).where(TaskDependency.task_id.in_(task_ids)))
    dependency_map: dict[int, list[int]] = {}
    for dep in result.scalars().all():
        dependency_map.setdefault(dep.task_id, []).append(dep.depends_on_task_id)
    return dependency_map


def _member_metrics(tasks: list[Task], members: list[dict], now: datetime) -> dict[int, dict]:
    metrics = {
        member["user_id"]: {
            "open_tasks": 0,
            "done_tasks": 0,
            "overdue_tasks": 0,
            "estimated_hours": 0.0,
        }
        for member in members
    }
    for task in tasks:
        if not task.assignee_id or task.assignee_id not in metrics:
            continue
        item = metrics[task.assignee_id]
        if _is_done(task):
            item["done_tasks"] += 1
        else:
            item["open_tasks"] += 1
            item["estimated_hours"] += float(task.estimated_hours or 0)
            if task.due_date and task.due_date < now:
                item["overdue_tasks"] += 1
    return metrics


@router.get("/project/{project_id}/overview", response_model=ApiResponse, summary="项目进度概览")
async def project_overview(project_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """项目完成率、各状态任务分布、成员工作量"""
    tasks = await _load_tasks(db, project_id)
    total = len(tasks)
    now = datetime.utcnow()
    status_counts = {"todo": 0, "in_progress": 0, "in_review": 0, "done": 0}

    for task in tasks:
        key = _enum_value(task.status)
        if key in status_counts:
            status_counts[key] += 1
        elif _is_done(task):
            status_counts["done"] += 1

    done_count = sum(1 for task in tasks if _is_done(task))
    completion_rate = round(done_count / total * 100, 1) if total > 0 else 0
    overdue = sum(1 for task in tasks if task.due_date and task.due_date < now and not _is_done(task))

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


@router.get("/project/{project_id}/risk-alerts", response_model=ApiResponse, summary="AI项目风险预警")
async def risk_alerts(project_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """基于真实任务状态、截止日期、依赖和成员负载生成风险预警。"""
    now = datetime.utcnow()
    tasks = await _load_tasks(db, project_id)
    members = await _load_members(db, project_id)
    task_map = {task.id: task for task in tasks}
    dependency_map = await _load_dependency_map(db, tasks)
    metrics = _member_metrics(tasks, members, now)

    open_tasks = [task for task in tasks if not _is_done(task)]
    overdue_tasks = [task for task in open_tasks if task.due_date and task.due_date < now]
    due_soon_tasks = [
        task for task in open_tasks
        if task.due_date and now <= task.due_date <= now + timedelta(days=3)
    ]
    unassigned_tasks = [task for task in open_tasks if not task.assignee_id]
    blocked_tasks = []
    for task in open_tasks:
        blockers = [
            task_map[dep_id] for dep_id in dependency_map.get(task.id, [])
            if dep_id in task_map and not _is_done(task_map[dep_id])
        ]
        if blockers:
            blocked_tasks.append({"task": task, "blockers": blockers})

    avg_open = sum(item["open_tasks"] for item in metrics.values()) / len(metrics) if metrics else 0
    overloaded = []
    for member in members:
        item = metrics.get(member["user_id"], {})
        if item.get("open_tasks", 0) >= max(4, avg_open + 2) or item.get("estimated_hours", 0) >= 32:
            overloaded.append({**member, **item})

    stalled_tasks = [
        task for task in open_tasks
        if task.update_time and task.update_time < now - timedelta(days=7)
    ]

    alerts = []
    if overdue_tasks:
        alerts.append({
            "level": "high",
            "title": "存在逾期任务",
            "message": f"{len(overdue_tasks)} 个任务已超过截止时间，建议优先处理。",
            "count": len(overdue_tasks),
            "tasks": [{"id": t.id, "title": t.title, "due_date": t.due_date.isoformat() if t.due_date else None} for t in overdue_tasks[:6]],
        })
    if blocked_tasks:
        alerts.append({
            "level": "high",
            "title": "依赖阻塞风险",
            "message": f"{len(blocked_tasks)} 个任务受未完成前置任务影响。",
            "count": len(blocked_tasks),
            "tasks": [
                {
                    "id": item["task"].id,
                    "title": item["task"].title,
                    "blockers": [{"id": b.id, "title": b.title} for b in item["blockers"][:3]],
                }
                for item in blocked_tasks[:6]
            ],
        })
    if overloaded:
        alerts.append({
            "level": "medium",
            "title": "成员负载不均衡",
            "message": f"{len(overloaded)} 位成员当前任务压力偏高，建议调整分配。",
            "count": len(overloaded),
            "members": overloaded[:6],
        })
    if due_soon_tasks:
        alerts.append({
            "level": "medium",
            "title": "近期截止任务集中",
            "message": f"{len(due_soon_tasks)} 个任务将在 3 天内到期。",
            "count": len(due_soon_tasks),
            "tasks": [{"id": t.id, "title": t.title, "due_date": t.due_date.isoformat() if t.due_date else None} for t in due_soon_tasks[:6]],
        })
    if unassigned_tasks:
        alerts.append({
            "level": "medium",
            "title": "存在未分配任务",
            "message": f"{len(unassigned_tasks)} 个未完成任务还没有负责人。",
            "count": len(unassigned_tasks),
            "tasks": [{"id": t.id, "title": t.title} for t in unassigned_tasks[:6]],
        })
    if stalled_tasks:
        alerts.append({
            "level": "low",
            "title": "任务长时间未更新",
            "message": f"{len(stalled_tasks)} 个未完成任务超过 7 天没有更新。",
            "count": len(stalled_tasks),
            "tasks": [{"id": t.id, "title": t.title, "update_time": t.update_time.isoformat()} for t in stalled_tasks[:6]],
        })
    if not alerts:
        alerts.append({
            "level": "success",
            "title": "暂无明显风险",
            "message": "当前项目进度、截止日期与成员负载处于相对稳定状态。",
            "count": 0,
        })

    return ApiResponse.ok(data={"alerts": alerts})


@router.get("/project/{project_id}/health", response_model=ApiResponse, summary="项目健康度评分")
async def project_health(project_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """从进度、排期、负载、协作四个维度计算项目健康度。"""
    now = datetime.utcnow()
    tasks = await _load_tasks(db, project_id)
    members = await _load_members(db, project_id)
    task_map = {task.id: task for task in tasks}
    dependency_map = await _load_dependency_map(db, tasks)
    metrics = _member_metrics(tasks, members, now)

    total = len(tasks)
    open_tasks = [task for task in tasks if not _is_done(task)]
    done = total - len(open_tasks)
    overdue = [task for task in open_tasks if task.due_date and task.due_date < now]
    due_soon = [task for task in open_tasks if task.due_date and now <= task.due_date <= now + timedelta(days=3)]
    unassigned = [task for task in open_tasks if not task.assignee_id]
    blocked = [
        task for task in open_tasks
        if any(dep_id in task_map and not _is_done(task_map[dep_id]) for dep_id in dependency_map.get(task.id, []))
    ]

    completion_rate = done / total * 100 if total else 0
    progress_score = round(completion_rate, 1)
    schedule_penalty = (len(overdue) / total * 75 if total else 0) + (len(due_soon) / total * 20 if total else 0)
    schedule_score = round(max(0, 100 - schedule_penalty), 1)

    open_counts = [item["open_tasks"] for item in metrics.values()]
    if len(open_counts) <= 1:
        workload_score = 100.0
    else:
        avg = sum(open_counts) / len(open_counts)
        spread = max(open_counts) - min(open_counts)
        workload_score = round(max(0, 100 - (spread / max(avg, 1)) * 22), 1)

    collaboration_penalty = (len(unassigned) / total * 65 if total else 0) + (len(blocked) / total * 35 if total else 0)
    collaboration_score = round(max(0, 100 - collaboration_penalty), 1)
    overall = round(
        progress_score * 0.3 + schedule_score * 0.3 + workload_score * 0.2 + collaboration_score * 0.2,
        1,
    )

    if overall >= 85:
        level = "excellent"
        summary = "项目整体健康，当前节奏良好。"
    elif overall >= 70:
        level = "good"
        summary = "项目基本可控，建议持续关注风险项。"
    elif overall >= 50:
        level = "warning"
        summary = "项目存在明显压力，需要尽快调整计划或分工。"
    else:
        level = "danger"
        summary = "项目风险较高，建议立即处理逾期、阻塞与未分配任务。"

    member_profiles = []
    for member in members:
        item = metrics.get(member["user_id"], {})
        done_tasks = item.get("done_tasks", 0)
        open_count = item.get("open_tasks", 0)
        member_profiles.append({
            **member,
            "open_tasks": open_count,
            "done_tasks": done_tasks,
            "overdue_tasks": item.get("overdue_tasks", 0),
            "estimated_hours": round(item.get("estimated_hours", 0), 1),
            "load_level": "high" if open_count >= 4 or item.get("estimated_hours", 0) >= 32 else "normal",
        })

    return ApiResponse.ok(data={
        "score": overall,
        "level": level,
        "summary": summary,
        "components": {
            "progress": progress_score,
            "schedule": schedule_score,
            "workload": workload_score,
            "collaboration": collaboration_score,
        },
        "metrics": {
            "total_tasks": total,
            "done_tasks": done,
            "open_tasks": len(open_tasks),
            "overdue_tasks": len(overdue),
            "due_soon_tasks": len(due_soon),
            "blocked_tasks": len(blocked),
            "unassigned_tasks": len(unassigned),
        },
        "member_profiles": member_profiles,
    })


@router.get("/project/{project_id}/smart-assignment", response_model=ApiResponse, summary="成员能力画像与智能任务分配")
async def smart_assignment(project_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """根据成员技能标签、任务关键词、当前负载生成可解释的分配建议。"""
    now = datetime.utcnow()
    tasks = await _load_tasks(db, project_id)
    members = await _load_members(db, project_id)
    metrics = _member_metrics(tasks, members, now)
    open_tasks = [task for task in tasks if not _is_done(task)]

    suggestions = []
    for task in sorted(open_tasks, key=lambda item: (item.assignee_id is not None, item.due_date or datetime.max, item.id)):
        keywords = _task_keywords(task)
        candidates = []
        for member in members:
            skills = {skill.lower() for skill in member["skill_tags"]}
            matched = sorted(skills & keywords)
            metric = metrics.get(member["user_id"], {})
            open_count = metric.get("open_tasks", 0)
            overdue_count = metric.get("overdue_tasks", 0)
            estimated_hours = metric.get("estimated_hours", 0)

            skill_score = min(45, len(matched) * 15)
            title_match = 15 if any(skill and skill in f"{task.title} {task.description or ''}".lower() for skill in skills) else 0
            availability_score = max(0, 35 - open_count * 5 - overdue_count * 6 - estimated_hours * 0.4)
            priority_bonus = {"urgent": 8, "high": 5, "medium": 2, "low": 0}.get(_enum_value(task.priority), 0)
            current_bonus = 6 if task.assignee_id == member["user_id"] else 0
            score = round(min(100, skill_score + title_match + availability_score + priority_bonus + current_bonus), 1)

            reasons = []
            if matched:
                reasons.append(f"技能匹配：{', '.join(matched[:4])}")
            if title_match:
                reasons.append("任务描述与成员技能存在关键词匹配")
            if open_count <= 2:
                reasons.append("当前负载较轻")
            elif open_count >= 4:
                reasons.append("当前负载偏高")
            if overdue_count:
                reasons.append(f"已有 {overdue_count} 个逾期任务，分配需谨慎")
            if task.assignee_id == member["user_id"]:
                reasons.append("当前负责人，保留上下文成本较低")
            if not reasons:
                reasons.append("暂无明显技能标签匹配，按负载均衡推荐")

            candidates.append({
                "user_id": member["user_id"],
                "username": member["username"],
                "skill_tags": member["skill_tags"],
                "score": score,
                "open_tasks": open_count,
                "estimated_hours": round(estimated_hours, 1),
                "matched_skills": matched,
                "reasons": reasons,
            })

        candidates.sort(key=lambda item: item["score"], reverse=True)
        suggestions.append({
            "task_id": task.id,
            "title": task.title,
            "priority": _enum_value(task.priority),
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "current_assignee_id": task.assignee_id,
            "task_keywords": sorted(keywords)[:8],
            "candidates": candidates[:3],
        })

    return ApiResponse.ok(data={
        "suggestions": suggestions[:20],
        "member_profiles": [
            {
                **member,
                **metrics.get(member["user_id"], {}),
            }
            for member in members
        ],
    })
