"""worker layer schema

Revision ID: 002_worker_layer
Revises: 001_initial
Create Date: 2026-03-12
"""

from alembic import op
import sqlalchemy as sa


revision = "002_worker_layer"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("task", sa.Column("claimed_by", sa.String(), nullable=True))
    op.add_column("task", sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("task", sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key("fk_task_claimed_by_agent", "task", "agent", ["claimed_by"], ["id"])

    op.create_table(
        "artifact",
        sa.Column("task_id", sa.String(), nullable=False),
        sa.Column("agent_id", sa.String(), nullable=False),
        sa.Column("artifact_type", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("content", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agent.id"]),
        sa.ForeignKeyConstraint(["task_id"], ["task.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_artifact_task_id", "artifact", ["task_id"])

    op.create_table(
        "notification",
        sa.Column("to_agent_id", sa.String(), nullable=False),
        sa.Column("from_agent_id", sa.String(), nullable=False),
        sa.Column("task_id", sa.String(), nullable=True),
        sa.Column("message", sa.String(), nullable=False),
        sa.Column("read", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["from_agent_id"], ["agent.id"]),
        sa.ForeignKeyConstraint(["task_id"], ["task.id"]),
        sa.ForeignKeyConstraint(["to_agent_id"], ["agent.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notification_to_agent_id", "notification", ["to_agent_id"])


def downgrade() -> None:
    op.drop_index("ix_notification_to_agent_id", table_name="notification")
    op.drop_table("notification")
    op.drop_index("ix_artifact_task_id", table_name="artifact")
    op.drop_table("artifact")
    op.drop_constraint("fk_task_claimed_by_agent", "task", type_="foreignkey")
    op.drop_column("task", "locked_until")
    op.drop_column("task", "claimed_at")
    op.drop_column("task", "claimed_by")
