"""Student profile (school, department, past courses) for the community view.

This is a ninth table on top of documents/teachback_mysql_schema.sql, which is left untouched.

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_profiles",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("university", sa.String(150), nullable=False, server_default=""),
        sa.Column("department", sa.String(150), nullable=False, server_default=""),
        sa.Column("university_key", sa.String(150), nullable=False, server_default=""),
        sa.Column("department_key", sa.String(150), nullable=False, server_default=""),
        sa.Column("year", sa.String(30), nullable=False, server_default=""),
        sa.Column("semester", sa.String(30), nullable=False, server_default=""),
        sa.Column("past_courses", sa.JSON, nullable=True),
        sa.Column("share_with_community", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_user_profiles_group", "user_profiles", ["university_key", "department_key"])


def downgrade() -> None:
    op.drop_table("user_profiles")
