"""
提示词模板基类，提供模板替换公共逻辑
各领域通过继承覆盖模板内容，模板变量统一用 {variable_name} 占位
"""
from typing import ClassVar


class PromptTemplates:
    """场景提示词模板容器基类"""

    # 项目生成 — 结构定义（JSON schema 说明）
    PROJECT_GEN_JSON_SCHEMA: ClassVar[str] = """
{{
  "phases": [
    {{
      "phase_name": "阶段名称",
      "description": "阶段简述",
      "tasks": ["任务1", "任务2", "任务3"]
    }}
  ],
  "suggestion": "项目管理建议（50字以内）"
}}"""

    # 项目生成 — system prompt
    PROJECT_GEN_SYSTEM: ClassVar[str] = "你是一位专业的项目管理 AI 助手，输出严格 JSON 格式。"

    # 项目生成 — user prompt 模板，变量: {name} {goal} {period} {domain}
    PROJECT_GEN_USER: ClassVar[str] = ""

    # 任务拆解 — system prompt
    BREAKDOWN_SYSTEM: ClassVar[str] = "你是一位任务规划专家，擅长将复杂任务拆解为可执行的子任务。"

    # 任务拆解 — 三种模式说明
    BREAKDOWN_MODES: ClassVar[dict] = {
        "tech": "按技术模块/组件拆解，每个子任务代表一个独立的开发模块",
        "steps": "按执行步骤拆解，从开始到完成的前后步骤",
        "roles": "按角色分工拆解，前端、后端、测试等不同角色的任务",
    }

    # 任务拆解 — user prompt 模板，变量: {mode_desc} {task_title} {task_desc}
    BREAKDOWN_USER: ClassVar[str] = ""

    # 周报 — system prompt
    REPORT_SYSTEM: ClassVar[str] = "你是一位专业的项目经理，擅长撰写项目周报。"

    # 周报 — user prompt 模板，变量: {project_name} {done} {in_progress} {completion_rate} {tasks_done_text} {tasks_planned_text}
    REPORT_USER: ClassVar[str] = ""

    # 全局对话 — system prompt 模板，变量: {domain_knowledge} {context_json}
    CHAT_SYSTEM: ClassVar[str] = ""

    # 全局对话 — 快捷提示语
    CHAT_HINTS: ClassVar[list[str]] = []

    # 领域描述（供工厂注册用）
    DOMAIN_LABEL: ClassVar[str] = "通用模式"
