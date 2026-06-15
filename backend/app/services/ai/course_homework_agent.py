"""
学生课程设计专属 Agent
内置课程设计6阶段标准流程、交付物检查清单、评分标准等知识库
"""
import json
from app.services.ai.base_agent import BaseAgent
from app.services.ai.prompts.course_homework import (
    PROJECT_GEN_USER_TEMPLATE,
    BREAKDOWN_USER_TEMPLATE,
    REPORT_USER_TEMPLATE,
    CHAT_SYSTEM_TEMPLATE,
    CHAT_HINTS,
)


class CourseHomeworkAgent(BaseAgent):
    """学生课程设计专属 Agent"""

    domain_key = "course_homework"
    domain_label = "课程设计/大作业"

    # 课程设计标准阶段与交付物清单（静态知识库）
    STANDARD_PHASES = [
        {
            "name": "需求分析",
            "description": "需求调研、功能列表梳理、可行性分析",
            "deliverables": ["需求规格说明书", "功能列表", "用户故事/用例图"],
            "score_weight": "15%",
        },
        {
            "name": "系统设计",
            "description": "ER图设计、数据库设计、接口文档、架构设计",
            "deliverables": ["ER图", "数据库设计文档", "API接口文档", "系统架构图", "模块划分说明"],
            "score_weight": "20%",
        },
        {
            "name": "编码实现",
            "description": "环境搭建、核心功能编码、前后端联调",
            "deliverables": ["项目源代码", "版本管理记录", "技术选型说明"],
            "score_weight": "30%",
        },
        {
            "name": "测试调试",
            "description": "单元测试、集成测试、Bug修复",
            "deliverables": ["测试用例文档", "测试报告", "Bug修复记录"],
            "score_weight": "15%",
        },
        {
            "name": "文档撰写",
            "description": "课程设计报告、用户手册、代码注释",
            "deliverables": ["课程设计报告", "用户手册", "代码注释审查"],
            "score_weight": "10%",
        },
        {
            "name": "答辩准备",
            "description": "答辩PPT、项目演示、技术要点总结",
            "deliverables": ["答辩PPT大纲", "演示DEMO", "技术要点总结", "常见问答准备"],
            "score_weight": "10%",
        },
    ]

    # 常用工具推荐（知识库）
    TOOL_RECOMMENDATIONS = {
        "ER图": "推荐使用 Draw.io / ProcessOn / Navicat Data Modeler",
        "接口文档": "推荐使用 Swagger / Apifox / Postman",
        "原型设计": "推荐使用 Figma / Axure / 墨刀",
        "项目管理": "推荐使用 TeamFlow / Teambition / 禅道",
        "代码管理": "推荐使用 Git + GitHub / Gitee",
        "UML图": "推荐使用 PlantUML / Draw.io / StarUML",
        "测试": "推荐使用 Jest / Pytest / Postman",
        "文档": "推荐使用 Markdown / LaTeX / Typora",
    }

    def suggest_system_role(self) -> str:
        return "你是一位高校课程设计指导教师，精通计算机类课程设计的规范流程与评分标准。"

    # ---------- 项目生成 ----------
    def build_generate_project_prompt(self, name: str, goal: str, period: str, domain: str) -> str:
        json_schema = """{{
  "phases": [
    {{
      "phase_name": "阶段名称（含交付物说明）",
      "description": "阶段简述与得分要点",
      "tasks": ["[交付物] 任务描述与得分要点"]
    }}
  ],
  "suggestion": "整体时间分配建议（50字以内）"
}}"""
        return PROJECT_GEN_USER_TEMPLATE.format(
            name=name, goal=goal, period=period, domain=domain, json_schema=json_schema
        )

    # ---------- 任务拆解 ----------
    def build_breakdown_task_prompt(self, task_title: str, task_desc: str, mode: str) -> str:
        mode_descs = {
            "tech": "按模块/功能点拆解，每个子任务代表一个独立的功能模块",
            "steps": "按执行步骤拆解，从前到后的操作步骤",
            "roles": "按交付物类型拆解，需求/设计/编码/测试/文档等不同角色的任务",
        }
        mode_desc = mode_descs.get(mode, mode_descs["steps"])
        return BREAKDOWN_USER_TEMPLATE.format(
            mode_desc=mode_desc, task_title=task_title, task_desc=task_desc or "无详细描述"
        )

    # ---------- 进度报告生成 ----------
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

    # ---------- 课程设计Agent 专属能力 ----------
    @classmethod
    def get_standard_phases(cls) -> list[dict]:
        """返回课程设计标准阶段列表（含交付物和分值）"""
        return cls.STANDARD_PHASES

    @classmethod
    def get_deliverable_checklist(cls) -> list[dict]:
        """获取完整交付物检查清单"""
        checklist = []
        for phase in cls.STANDARD_PHASES:
            for d in phase["deliverables"]:
                checklist.append({
                    "phase": phase["name"],
                    "deliverable": d,
                    "score_weight": phase["score_weight"],
                })
        return checklist

    @classmethod
    def recommend_tool(cls, keyword: str) -> str | None:
        """根据关键词推荐工具"""
        for k, v in cls.TOOL_RECOMMENDATIONS.items():
            if k in keyword:
                return v
        return None

    @classmethod
    def get_report_template(cls, report_type: str = "progress") -> str:
        """
        返回课程设计报告框架模板
        report_type: progress(进度), midterm(中期), final(结项)
        """
        templates = {
            "progress": """# {project_name} 进度报告

## 1. 当前进度概况
- 整体完成率：{completion_rate}%
- 已完成任务：{done} 项
- 进行中任务：{in_progress} 项

## 2. 已完成工作及成果
（列出本周完成的具体功能和产出）

## 3. 遇到的问题与解决思路
（描述技术难点及解决方案）

## 4. 下一步计划
（列出下周计划完成的任务）

## 5. 整体进度评估
（评估是否能按期完成、是否需要调整计划）
""",
            "midterm": """# {project_name} 中期检查报告

## 1. 项目概述
## 2. 已完成工作
## 3. 阶段性成果展示
## 4. 遇到的问题与解决方案
## 5. 后续工作计划
## 6. 指导教师意见（留空）
""",
            "final": """# {project_name} 课程设计结项报告

## 1. 项目背景与目标
## 2. 系统架构设计
## 3. 核心功能实现
## 4. 数据库设计
## 5. 测试方案与结果
## 6. 项目总结与心得
## 7. 参考文献
""",
        }
        return templates.get(report_type, templates["progress"])
