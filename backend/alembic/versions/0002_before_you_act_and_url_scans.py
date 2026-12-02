"""Add before_you_act_assessments and url_scans tables (Modules 03 and 04).

Revision ID: 0002_before_you_act_and_url
Revises: 0001_initial_module_01
Create Date: 2026-11-30 19:10:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_before_you_act_and_url"
down_revision: Union[str, Sequence[str], None] = "0001_initial_module_01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "before_you_act_assessments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("scenario_type", sa.String(length=64), nullable=False),
        sa.Column("user_situation", sa.Text(), nullable=False),
        sa.Column("channel", sa.String(length=64), nullable=True),
        sa.Column("amount_involved", sa.String(length=64), nullable=True),
        sa.Column("risk_category", sa.String(length=64), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("evidence_strength", sa.String(length=32), nullable=False),
        sa.Column("identified_risks", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("immediate_safety_advice", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("what_not_to_do", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("safer_verification_steps", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("official_resources", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("limitations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("analysis_method", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_before_you_act_assessments_user_id",
        "before_you_act_assessments",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_before_you_act_user_created",
        "before_you_act_assessments",
        ["user_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "url_scans",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("submitted_url", sa.Text(), nullable=False),
        sa.Column("normalized_url", sa.Text(), nullable=False),
        sa.Column("scheme", sa.String(length=16), nullable=False),
        sa.Column("hostname", sa.String(length=255), nullable=False),
        sa.Column("is_https", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_shortener", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_ip_host", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("has_homograph_risk", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("ssrf_blocked", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("risk_category", sa.String(length=64), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("evidence_strength", sa.String(length=32), nullable=False),
        sa.Column("detected_indicators", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("recommendations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("limitations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("analysis_method", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_url_scans_user_id", "url_scans", ["user_id"], unique=False)
    op.create_index(
        "ix_url_scans_user_created",
        "url_scans",
        ["user_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_url_scans_user_created", table_name="url_scans")
    op.drop_index("ix_url_scans_user_id", table_name="url_scans")
    op.drop_table("url_scans")

    op.drop_index("ix_before_you_act_user_created", table_name="before_you_act_assessments")
    op.drop_index("ix_before_you_act_assessments_user_id", table_name="before_you_act_assessments")
    op.drop_table("before_you_act_assessments")
