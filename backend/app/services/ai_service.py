"""
AI 智能服务层 — 统一封装豆包 API 调用
特性：配置开关控制、调用失败自动降级、不影响主业务
v2.0: 新增领域化 Agent 支持，内置软件研发/课程设计两大领域引擎
"""
import json
import logging
import httpx
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger("teamflow.ai")

# AI 功能开关：通过环境变量 AI_ENABLED=true 启用，API Key 为空时自动禁用
AI_AVAILABLE = bool(settings.AI_ENABLED and settings.DOUBAO_API_KEY)

# ----- Agent 工厂延迟导入 -----
_agents_initialized = False


def _init_agents():
    """延迟注册所有领域 Agent（避免循环导入）"""
    global _agents_initialized
    if _agents_initialized:
        return
    from app.services.ai.base_agent import AgentFactory
    from app.services.ai.general_agent import GeneralAgent
    from app.services.ai.dev_project_agent import DevProjectAgent
    from app.services.ai.course_homework_agent import CourseHomeworkAgent

    AgentFactory.register(GeneralAgent())
    AgentFactory.register(DevProjectAgent())
    AgentFactory.register(CourseHomeworkAgent())
    _agents_initialized = True


async def _call_doubao(messages: list[dict], temperature: float = 0.7, max_tokens: int = 4096) -> str:
    """底层豆包 API 调用，统一错误处理"""
    if not AI_AVAILABLE:
        return "[AI 服务未启用，请在 .env 中配置 DOUBAO_API_KEY 并将 AI_ENABLED 设为 true]"

    url = f"{settings.DOUBAO_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.DOUBAO_API_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "model": settings.DOUBAO_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(url, json=body, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                return data["choices"][0]["message"]["content"]
            else:
                logger.error(f"豆包 API 错误: {resp.status_code} {resp.text}")
                return "[AI 服务暂时不可用，请稍后重试]"
    except Exception as e:
        logger.error(f"豆包 API 调用异常: {e}")
        return "[AI 服务连接失败，系统已自动降级]"


def _get_agent(ai_domain: str = "general"):
    """获取对应领域的 Agent 实例"""
    _init_agents()
    from app.services.ai.base_agent import AgentFactory
    return AgentFactory.get(ai_domain)


class AiService:
    """AI 智能助手服务（v2.0 — 支持领域化 Agent）"""

    # ---------- 1. AI 项目一键生成 ----------
    @staticmethod
    async def generate_project(name: str, goal: str, period: str, domain: str, ai_domain: str = "general") -> dict:
        """
        输入项目名称、目标、周期、领域 → AI 拆解阶段、返回看板列和任务清单
        ai_domain: 领域化 Agent 类型 (general / software_dev / course_homework)
        """
        agent = _get_agent(ai_domain)
        user_prompt = agent.build_generate_project_prompt(name, goal, period, domain)

        messages = [
            {"role": "system", "content": agent.suggest_system_role()},
            {"role": "user", "content": user_prompt},
        ]

        result = await _call_doubao(messages, temperature=0.8, max_tokens=3000)
        try:
            result = result.strip()
            if result.startswith("```"):
                result = result.split("\n", 1)[1].rsplit("```", 1)[0]
            parsed = json.loads(result)
            # 注入 Agent 的静态阶段定义（当 AI 未返回阶段时）
            if not parsed.get("phases") and hasattr(agent, "get_standard_phases"):
                parsed["phases"] = agent.get_standard_phases()
            return parsed
        except json.JSONDecodeError:
            return {"phases": [], "suggestion": result, "error": "AI 返回格式异常"}

    # ---------- 2. AI 任务智能拆解 ----------
    @staticmethod
    async def breakdown_task(task_title: str, task_desc: str, mode: str = "steps", ai_domain: str = "general") -> dict:
        """
        将父任务拆解为子任务，支持三种模式：
        - tech: 按技术模块拆分
        - steps: 按执行步骤拆分
        - roles: 按角色分工拆分
        ai_domain: 领域化 Agent 类型
        """
        agent = _get_agent(ai_domain)
        user_prompt = agent.build_breakdown_task_prompt(task_title, task_desc, mode)

        messages = [
            {"role": "system", "content": agent.suggest_system_role()},
            {"role": "user", "content": user_prompt},
        ]

        result = await _call_doubao(messages, temperature=0.7, max_tokens=2000)
        try:
            result = result.strip()
            if result.startswith("```"):
                result = result.split("\n", 1)[1].rsplit("```", 1)[0]
            return json.loads(result)
        except json.JSONDecodeError:
            return {"subtasks": [], "error": "AI 返回格式异常"}

    # ---------- 3. AI 自动周报 ----------
    @staticmethod
    async def generate_weekly_report(
        project_name: str, stats: dict, tasks_done: list[str], tasks_planned: list[str],
        ai_domain: str = "general"
    ) -> str:
        """
        汇总项目一周数据，生成完整 Markdown 周报
        ai_domain: 领域化 Agent 类型
        """
        agent = _get_agent(ai_domain)
        user_prompt = agent.build_weekly_report_prompt(project_name, stats, tasks_done, tasks_planned)

        messages = [
            {"role": "system", "content": agent.suggest_system_role()},
            {"role": "user", "content": user_prompt},
        ]

        return await _call_doubao(messages, temperature=0.6, max_tokens=1500)

    # ---------- 4. 全局 AI 对话 ----------
    @staticmethod
    async def chat(user_message: str, context: dict = None, ai_domain: str = "general") -> str:
        """
        全局 AI 助手对话接口，支持自然语言查询项目数据和操作
        ai_domain: 领域化 Agent 类型
        """
        agent = _get_agent(ai_domain)
        system_prompt = agent.build_chat_prompt(user_message, context or {})

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        return await _call_doubao(messages, temperature=0.7, max_tokens=2000)

    # ---------- 5. 智能补全 ----------
    @staticmethod
    async def autocomplete_description(title: str) -> str:
        """根据任务标题智能生成描述内容"""
        prompt = f"""请为以下任务标题生成一段简要的任务描述（50-100字，直接返回描述文本，不要加前缀）：

任务标题：{title}

要求：描述清晰、包含验收标准、可执行"""

        messages = [
            {"role": "system", "content": "你是一位技术文档撰写专家。"},
            {"role": "user", "content": prompt},
        ]

        return await _call_doubao(messages, temperature=0.7, max_tokens=300)

    # ---------- 6. 评论润色 ----------
    @staticmethod
    async def polish_comment(text: str, style: str = "professional") -> str:
        """
        评论内容润色，三种风格：
        - professional: 专业正式
        - friendly: 友好轻松
        - concise: 简洁直接
        """
        style_prompts = {
            "professional": "改写为专业、正式的商务语气",
            "friendly": "改写为友好、轻松的团队沟通语气",
            "concise": "保持核心信息，精简为最短表达",
        }
        style_desc = style_prompts.get(style, style_prompts["professional"])

        prompt = f"""请将以下评论内容{style_desc}。直接返回改写后的文本，不要加任何前缀说明。

原文：{text}"""

        messages = [
            {"role": "system", "content": "你是一位专业的内容编辑。"},
            {"role": "user", "content": prompt},
        ]

        return await _call_doubao(messages, temperature=0.5, max_tokens=300)

    # ---------- 7. 获取可用领域列表 ----------
    @staticmethod
    def get_available_domains() -> list[dict]:
        """返回所有已注册的领域（供前端选择器使用）"""
        _init_agents()
        from app.services.ai.base_agent import AgentFactory
        return AgentFactory.list_domains()
