"""Initial schema: the 8 TeachBack tables (matches documents/teachback_mysql_schema.sql).

Revision ID: 0001
Revises:
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

LONGTEXT = sa.Text().with_variant(mysql.LONGTEXT(), "mysql")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(50), nullable=False, server_default="student"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_users_email", "users", ["email"])

    op.create_table(
        "courses",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_courses_user_id", "courses", ["user_id"])

    op.create_table(
        "materials",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("course_id", sa.Integer, sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("raw_text", LONGTEXT, nullable=False),
        sa.Column("file_path", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_materials_course_id", "materials", ["course_id"])

    op.create_table(
        "concepts",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("course_id", sa.Integer, sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("difficulty", sa.Integer, nullable=False, server_default="1"),
        sa.CheckConstraint("difficulty BETWEEN 1 AND 5", name="chk_concepts_difficulty"),
    )
    op.create_index("idx_concepts_course_id", "concepts", ["course_id"])

    op.create_table(
        "concept_edges",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("course_id", sa.Integer, sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_concept_id", sa.Integer, sa.ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_concept_id", sa.Integer, sa.ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("relation_type", sa.String(50), nullable=False, server_default="prerequisite"),
        sa.UniqueConstraint("source_concept_id", "target_concept_id", name="uq_concept_edge"),
        sa.CheckConstraint("source_concept_id <> target_concept_id", name="chk_concept_edge_no_self_loop"),
    )
    op.create_index("idx_concept_edges_course_id", "concept_edges", ["course_id"])
    op.create_index("idx_concept_edges_source", "concept_edges", ["source_concept_id"])
    op.create_index("idx_concept_edges_target", "concept_edges", ["target_concept_id"])

    op.create_table(
        "teachback_sessions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("course_id", sa.Integer, sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("concept_id", sa.Integer, sa.ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="active"),
        sa.Column("overall_score", sa.Float, nullable=True),
        sa.Column("summary_feedback", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('active', 'completed')", name="chk_sessions_status"),
        sa.CheckConstraint(
            "overall_score IS NULL OR (overall_score >= 0 AND overall_score <= 100)", name="chk_sessions_score"
        ),
    )
    op.create_index("idx_teachback_sessions_user_id", "teachback_sessions", ["user_id"])
    op.create_index("idx_teachback_sessions_course_id", "teachback_sessions", ["course_id"])
    op.create_index("idx_teachback_sessions_concept_id", "teachback_sessions", ["concept_id"])

    op.create_table(
        "session_messages",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "session_id", sa.Integer, sa.ForeignKey("teachback_sessions.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", LONGTEXT, nullable=False),
        sa.Column("agent_metadata", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("role IN ('student', 'agent')", name="chk_messages_role"),
    )
    op.create_index("idx_session_messages_session_id", "session_messages", ["session_id"])

    op.create_table(
        "student_concept_states",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("concept_id", sa.Integer, sa.ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mastery_score", sa.Float, nullable=False, server_default="0"),
        sa.Column("status", sa.String(30), nullable=False, server_default="not_started"),
        sa.Column("misconceptions", sa.JSON, nullable=True),
        sa.Column("last_assessed_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "concept_id", name="uq_user_concept_state"),
        sa.CheckConstraint("mastery_score >= 0 AND mastery_score <= 100", name="chk_states_score"),
        sa.CheckConstraint(
            "status IN ('not_started', 'needs_review', 'misconception', 'mastered')", name="chk_states_status"
        ),
    )
    op.create_index("idx_student_concept_states_user_id", "student_concept_states", ["user_id"])
    op.create_index("idx_student_concept_states_concept_id", "student_concept_states", ["concept_id"])


def downgrade() -> None:
    for table in (
        "student_concept_states",
        "session_messages",
        "teachback_sessions",
        "concept_edges",
        "concepts",
        "materials",
        "courses",
        "users",
    ):
        op.drop_table(table)
