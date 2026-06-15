"""
AI 智能助手接口
项目生成、任务拆解、周报、全局对话、智能补全、评论润色
v2.0: 新增 domain 参数支持领域化 Agent 切换
"""
from fastapi import APIRouter, Depends
from app.core.dependencies import get_current_user
from app.core.response import ApiResponse
from app.models.user import User
from app.services.ai_service import AiService
from app.schemas.ai import (
    GenerateProjectRequest,
    BreakdownTaskRequest,
    WeeklyReportRequest,
    ChatRequest,
    AutocompleteRequest,
    PolishRequest,
)

router = APIRouter()


# ---------- 辅助：获取领域列表 ----------
@router.get("/domains", response_model=ApiResponse, summary="获取可用AI领域列表")
async def list_domains():
    """返回所有已注册的领域化 Agent 列表，供前端选择器使用"""
    domains = AiService.get_available_domains()
    return ApiResponse.ok(data=domains)


# ---------- AI 项目生成 ----------
@router.post("/generate-project", response_model=ApiResponse, summary="AI 项目一键生成")
async def generate_project(body: GenerateProjectRequest, user: User = Depends(get_current_user)):
    """输入项目名称、目标、周期、领域 → AI 拆解阶段并返回看板列和任务清单"""
    result = await AiService.generate_project(
        body.name, body.goal, body.period, body.domain, body.ai_domain
    )
    return ApiResponse.ok(data=result)


# ---------- AI 任务智能拆解 ----------
@router.post("/breakdown-task", response_model=ApiResponse, summary="AI 任务智能拆解")
async def breakdown_task(body: BreakdownTaskRequest, user: User = Depends(get_current_user)):
    """将父任务拆解为子任务，支持 tech/steps/roles 三种模式"""
    result = await AiService.breakdown_task(body.task_title, body.task_desc, body.mode, body.ai_domain)
    return ApiResponse.ok(data=result)


# ---------- AI 自动周报 ----------
@router.post("/weekly-report", response_model=ApiResponse, summary="AI 自动周报")
async def weekly_report(body: WeeklyReportRequest, user: User = Depends(get_current_user)):
    """汇总项目数据，生成 Markdown 格式周报"""
    content = await AiService.generate_weekly_report(
        body.project_name, body.stats, body.tasks_done, body.tasks_planned, body.ai_domain
    )
    return ApiResponse.ok(data={"content": content})


# ---------- 全局 AI 助手对话 ----------
@router.post("/chat", response_model=ApiResponse, summary="全局 AI 助手对话")
async def chat(body: ChatRequest, user: User = Depends(get_current_user)):
    """自然语言对话，查询项目数据、获取建议"""
    reply = await AiService.chat(body.message, body.context, body.ai_domain)
    return ApiResponse.ok(data={"reply": reply})


# ---------- AI 智能补全任务描述 ----------
@router.post("/autocomplete", response_model=ApiResponse, summary="AI 智能补全任务描述")
async def autocomplete(body: AutocompleteRequest, user: User = Depends(get_current_user)):
    """根据任务标题自动生成描述内容"""
    description = await AiService.autocomplete_description(body.title)
    return ApiResponse.ok(data={"description": description})


# ---------- AI 评论润色 ----------
@router.post("/polish", response_model=ApiResponse, summary="AI 评论润色")
async def polish(body: PolishRequest, user: User = Depends(get_current_user)):
    """评论内容润色，支持 professional/friendly/concise 三种风格"""
    polished = await AiService.polish_comment(body.text, body.style)
    return ApiResponse.ok(data={"polished": polished})
