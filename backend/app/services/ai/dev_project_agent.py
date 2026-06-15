"""
软件研发专属 Agent
内置标准研发流程（需求评审→架构设计→前端→后端→联调测试→上线交付）
输出带有技术栈标注、验收标准、风险识别的专业结果
"""
import json
from app.services.ai.base_agent import BaseAgent
from app.services.ai.prompts.dev_project import (
    PROJECT_GEN_USER_TEMPLATE,
    BREAKDOWN_USER_TEMPLATE,
    REPORT_USER_TEMPLATE,
    CHAT_SYSTEM_TEMPLATE,
    CHAT_HINTS,
)


class DevProjectAgent(BaseAgent):
    """软件研发专属 Agent"""

    domain_key = "software_dev"
    domain_label = "软件研发"

    # 标准研发阶段定义（静态知识库）
    STANDARD_PHASES = [
        {"name": "需求评审", "description": "需求文档撰写、原型评审、技术可行性分析"},
        {"name": "架构设计", "description": "系统架构图、技术选型、数据库设计、接口定义"},
        {"name": "前端开发", "description": "页面开发、组件封装、状态管理、前端联调"},
        {"name": "后端开发", "description": "API开发、业务逻辑、数据层、中间件集成"},
        {"name": "联调测试", "description": "前后端联调、单元测试、集成测试、性能测试"},
        {"name": "上线交付", "description": "部署配置、灰度发布、监控告警、交付文档"},
    ]

    # 技术栈关键词映射（供任务分配推荐使用）
    TECH_STACK_KEYWORDS = {
        "前端": ["前端", "Vue", "React", "UI", "页面", "组件", "CSS", "HTML", "JS", "TypeScript"],
        "后端": ["后端", "API", "接口", "服务", "数据库", "Python", "Java", "Go", "Node", "中间件"],
        "算法": ["算法", "模型", "机器学习", "深度学习", "推荐", "NLP", "CV"],
        "测试": ["测试", "单元测试", "集成测试", "性能测试", "自动化测试", "QA"],
        "DevOps": ["部署", "CI/CD", "Docker", "K8s", "运维", "监控", "Kubernetes"],
    }

    def suggest_system_role(self) -> str:
        return "你是一位资深技术项目管理者兼软件架构师，精通前后端开发及 DevOps 全流程。"

    # ---------- 项目生成 ----------
    def build_generate_project_prompt(self, name: str, goal: str, period: str, domain: str) -> str:
        json_schema = """{{
  "phases": [
    {{
      "phase_name": "阶段名称",
      "description": "阶段简述与技术要点",
      "tasks": ["[技术栈] 任务1", "[技术栈] 任务2"]
    }}
  ],
  "suggestion": "项目管理与技术建议（50字以内）"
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
        return CHAT_SYSTEM_TEMPLATE.format(context_json=context_json)

    @staticmethod
    def get_chat_hints() -> list[str]:
        return CHAT_HINTS

    # ---------- 研发Agent 专属能力 ----------
    @classmethod
    def classify_tech_stack(cls, task_title: str) -> str:
        """根据任务标题自动识别技术栈类别"""
        title_lower = task_title.lower()
        for category, keywords in cls.TECH_STACK_KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in title_lower:
                    return category
        return "后端"  # 默认归为后端

    @classmethod
    def get_standard_phases(cls) -> list[dict]:
        """返回标准研发阶段列表"""
        return cls.STANDARD_PHASES

    @classmethod
    def match_member_by_skills(cls, task_tech_stack: str, member_skills: list[str]) -> int:
        """
        根据成员技能标签与任务技术栈的匹配度返回评分（0-100）
        供前端做智能分配推荐使用
        """
        if not member_skills:
            return 40  # 没有技能标签则给基础分
        score = 0
        stack_lower = task_tech_stack.lower()
        for skill in member_skills:
            if skill.lower() in stack_lower or stack_lower in skill.lower():
                score += 40  # 直接匹配高分
            else:
                # 模糊匹配：技能关键词与技术栈相关
                for category, keywords in cls.TECH_STACK_KEYWORDS.items():
                    if any(kw.lower() in skill.lower() for kw in keywords):
                        if stack_lower in category.lower():
                            score += 15
                            break
        return min(score, 100)
