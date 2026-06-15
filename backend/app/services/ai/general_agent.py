"""
通用模式 Agent
兼容原有 AiService 逻辑，不做领域特化
"""
import json
from app.services.ai.base_agent import BaseAgent
from app.services.ai.prompts.general import (
    PROJECT_GEN_USER_TEMPLATE,
    BREAKDOWN_USER_TEMPLATE,
    REPORT_USER_TEMPLATE,
    CHAT_SYSTEM_TEMPLATE,
    CHAT_HINTS,
)


class GeneralAgent(BaseAgent):
    """通用模式 Agent — 与原有 AiService 行为一致"""

    domain_key = "general"
    domain_label = "通用模式"

    def suggest_system_role(self) -> str:
        return "你是一位专业的项目管理 AI 助手，输出严格 JSON 格式。"

    # ---------- 项目生成 ----------
    def build_generate_project_prompt(self, name: str, goal: str, period: str, domain: str) -> str:
        json_schema = """{{
  "phases": [
    {{
      "phase_name": "阶段名称",
      "description": "阶段简述",
      "tasks": ["任务1", "任务2", "任务3"]
    }}
  ],
  "suggestion": "项目管理建议（50字以内）"
}}"""
        return PROJECT_GEN_USER_TEMPLATE.format(
            name=name, goal=goal, period=period, domain=domain, json_schema=json_schema
        )

    # ---------- 任务拆解 ----------
    def build_breakdown_task_prompt(self, task_title: str, task_desc: str, mode: str) -> str:
        mode_descs = {
            "tech": "按技术模块/组件拆解，每个子任务代表一个独立的开发模块",
            "steps": "按执行步骤拆解，从开始到完成的前后步骤",
            "roles": "按角色分工拆解，前端、后端、测试等不同角色的任务",
        }
        mode_desc = mode_descs.get(mode, mode_descs["steps"])
        return BREAKDOWN_USER_TEMPLATE.format(
            mode_desc=mode_desc, task_title=task_title, task_desc=task_desc or "无详细描述"
        )

    # ---------- 周报生成 ----------
    def build_weekly_report_prompt(
        self, project_name: str, stats: dict, tasks_done: list[str], tasks_planned: list[str]
    ) -> str:
        tasks_done_text = "\n".join(f"- {t}" for t in tasks_done) if tasks_done else "- 暂无"
        tasks_planned_text = "\n".join(f"- {t}" for t in tasks_planned) if tasks_planned else "- 待规划"
        return REPORT_USER_TEMPLATE.format(
            project_name=project_name,
            done=stats.get("done", 0),
            in_progress=stats.get("in_progress", 0),
            completion_rate=stats.get("completion_rate", 0),
            tasks_done_text=tasks_done_text,
            tasks_planned_text=tasks_planned_text,
        )

    # ---------- 全局对话 ----------
    def build_chat_prompt(self, user_message: str, context: dict) -> str:
        context_json = json.dumps(context or {}, ensure_ascii=False)
        system_prompt = CHAT_SYSTEM_TEMPLATE.format(context_json=context_json)
        return system_prompt

    @staticmethod
    def get_chat_hints() -> list[str]:
        return CHAT_HINTS
