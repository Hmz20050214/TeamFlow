"""
AI Agent 基类与工厂
设计思路：
- 基类定义统一调用入口，各领域 Agent 只需实现 suggest_system_role 和覆盖各场景的 build_prompt 方法
- 工厂方法根据 domain 参数自动选择对应 Agent 实例，兼容旧接口（domain 默认 general）
- 新增领域只需新建子类并在工厂注册，无需修改业务代码
- 底层 AI 调用仍复用统一的 _call_doubao，不改动原有降级容错机制
"""
import json
import logging
from abc import ABC, abstractmethod
from typing import Any

logger = logging.getLogger("teamflow.ai")


class BaseAgent(ABC):
    """AI Agent 抽象基类，定义统一调用入口与场景方法"""

    # 子类覆盖：领域标识
    domain_key: str = "general"

    # ---------- 子类可覆盖的 prompt 构建方法 ----------

    @abstractmethod
    def suggest_system_role(self) -> str:
        """返回本 Agent 的 system prompt 角色设定"""
        ...

    def build_generate_project_prompt(self, name: str, goal: str, period: str, domain: str) -> str:
        """构建项目生成的 user prompt，子类可覆盖以注入领域上下文"""
        raise NotImplementedError

    def build_breakdown_task_prompt(self, task_title: str, task_desc: str, mode: str) -> str:
        """构建任务拆解的 user prompt"""
        raise NotImplementedError

    def build_weekly_report_prompt(
        self, project_name: str, stats: dict, tasks_done: list[str], tasks_planned: list[str]
    ) -> str:
        """构建周报生成的 user prompt"""
        raise NotImplementedError

    def build_chat_prompt(self, user_message: str, context: dict) -> str:
        """构建全局对话的 system prompt，子类覆盖以注入领域知识"""
        raise NotImplementedError

    # ---------- 工具方法 ----------

    @staticmethod
    def _safe_parse_json(raw: str) -> dict:
        """安全解析 AI 返回的 JSON，兼容 markdown 代码块包裹"""
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"error": "AI 返回格式异常", "raw": raw[:200]}

    @staticmethod
    def _build_json_instruction(json_schema: str) -> str:
        """生成 JSON 输出约束说明"""
        return f"""请只返回如下 JSON 结构（不要包含markdown代码块标记）：
{json_schema}

要求：
1. 任务数量合理（每个阶段3-6个任务）
2. 阶段之间有逻辑先后顺序
3. 任务描述清晰、可执行、粒度适中"""


class AgentFactory:
    """Agent 工厂，根据 domain 参数选择对应 Agent 实例"""

    _agents: dict[str, BaseAgent] = {}

    @classmethod
    def register(cls, agent: BaseAgent):
        """注册 Agent 实例"""
        cls._agents[agent.domain_key] = agent

    @classmethod
    def get(cls, domain: str = "general") -> BaseAgent:
        """根据领域标识获取 Agent 实例，默认返回通用 Agent"""
        agent = cls._agents.get(domain)
        if agent is None:
            logger.warning(f"未知领域标识 {domain}，降级使用通用 Agent")
            agent = cls._agents.get("general")
        if agent is None:
            raise RuntimeError("AgentFactory 未注册任何 Agent，请检查初始化逻辑")
        return agent

    @classmethod
    def list_domains(cls) -> list[dict]:
        """列出所有已注册的领域（供前端下拉框使用）"""
        return [
            {"key": a.domain_key, "label": getattr(a, "domain_label", a.domain_key)}
            for a in cls._agents.values()
        ]
