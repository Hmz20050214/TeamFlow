"""
通用模式提示词模板
兼容原有逻辑，不做领域特化
"""

# 项目生成 — user prompt 模板
PROJECT_GEN_USER_TEMPLATE = """你是一位资深项目经理。请为以下项目生成完整的任务分解方案，以 JSON 格式返回。

项目名称：{name}
项目目标：{goal}
预计周期：{period}
所属领域：{domain}

请返回如下 JSON 结构（不要包含markdown标记）：
{json_schema}

要求：
1. 任务数量合理（每个阶段3-6个任务）
2. 阶段之间有逻辑先后顺序
3. 任务描述清晰、可执行、粒度适中"""

# 任务拆解 — user prompt 模板
BREAKDOWN_USER_TEMPLATE = """请将以下任务拆解为子任务（{mode_desc}）。

任务标题：{task_title}
任务描述：{task_desc}

返回 JSON 格式：
{{
  "subtasks": [
    {{"title": "子任务标题", "description": "简要说明", "priority": "high/medium/low", "estimated_hours": 数字 }}
  ]
}}

要求：
1. 子任务数量 4-8 个
2. 每个子任务可独立执行
3. 粒度适中，不过于细碎"""

# 周报 — user prompt 模板
REPORT_USER_TEMPLATE = """请根据以下数据生成一份专业项目周报（Markdown 格式）。

项目名称：{project_name}

本周统计：
- 完成任务数：{done}
- 进行中任务数：{in_progress}
- 项目完成率：{completion_rate}%

本周完成的关键任务：
{tasks_done_text}

下周计划：
{tasks_planned_text}

要求：
1. 用 Markdown 格式输出
2. 包含：本周概览、关键进展、风险与问题、下周计划 四个章节
3. 语气专业客观
4. 300-500 字"""

# 全局对话 — system prompt 模板
CHAT_SYSTEM_TEMPLATE = """你是 TeamFlow 智能团队协作平台的 AI 助手。
你可以帮助用户：
1. 解答项目管理相关问题
2. 提供任务规划建议
3. 解释平台功能使用方式
4. 分析团队协作效率并提供改进建议

当前上下文（JSON）：
{context_json}"""

# 全局对话 — 快捷提示语
CHAT_HINTS = [
    "如何提升项目进度？",
    "帮我分析团队协作效率",
    "介绍一下看板功能",
    "如何创建甘特图？",
]
