"""
AI 相关 Pydantic 请求/响应模型
v2.0: 扩展 domain 字段支持领域化 Agent
"""
from pydantic import BaseModel, Field
from typing import Optional


class GenerateProjectRequest(BaseModel):
    """AI 项目生成请求"""
    name: str = Field(..., min_length=1, max_length=100, description="项目名称")
    goal: str = Field(..., min_length=1, max_length=500, description="项目目标")
    period: str = Field(default="1个月", max_length=50, description="预计周期")
    domain: str = Field(default="通用", max_length=50, description="所属领域")
    ai_domain: str = Field(default="general", max_length=30, description="领域化Agent类型(general/software_dev/course_homework)")


class BreakdownTaskRequest(BaseModel):
    """AI 任务拆解请求"""
    task_title: str = Field(..., min_length=1, max_length=200, description="任务标题")
    task_desc: str = Field(default="", max_length=1000, description="任务描述")
    mode: str = Field(default="steps", pattern="^(tech|steps|roles)$", description="拆解模式")
    ai_domain: str = Field(default="general", max_length=30, description="领域化Agent类型")


class WeeklyReportRequest(BaseModel):
    """AI 周报生成请求"""
    project_name: str = Field(..., min_length=1, max_length=100, description="项目名称")
    stats: dict = Field(..., description="统计数据 {done, in_progress, completion_rate}")
    tasks_done: list[str] = Field(default_factory=list, description="已完成任务列表")
    tasks_planned: list[str] = Field(default_factory=list, description="下周计划任务列表")
    ai_domain: str = Field(default="general", max_length=30, description="领域化Agent类型")


class ChatRequest(BaseModel):
    """AI 对话请求"""
    message: str = Field(..., min_length=1, max_length=2000, description="用户消息")
    context: dict = Field(default_factory=dict, description="上下文数据")
    ai_domain: str = Field(default="general", max_length=30, description="领域化Agent类型")


class AutocompleteRequest(BaseModel):
    """AI 智能补全请求"""
    title: str = Field(..., min_length=1, max_length=200, description="任务标题")


class PolishRequest(BaseModel):
    """AI 评论润色请求"""
    text: str = Field(..., min_length=1, max_length=2000, description="原文")
    style: str = Field(default="professional", pattern="^(professional|friendly|concise)$", description="风格")


class DomainOption(BaseModel):
    """领域选项（供前端下拉框使用）"""
    key: str = Field(..., description="领域标识")
    label: str = Field(..., description="领域中文名")
