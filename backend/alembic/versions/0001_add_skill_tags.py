"""添加用户技能标签字段

Revision ID: 0001_add_skill_tags
Create Date: 2026-06-14

为 user 表新增 skill_tags 字段（TEXT, 存储JSON数组），
供软件研发 Agent 做任务智能分配使用。
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0001_add_skill_tags"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("user", sa.Column("skill_tags", sa.Text(), nullable=True,
                                     server_default="[]", comment="技能标签JSON数组"))


def downgrade() -> None:
    op.drop_column("user", "skill_tags")
