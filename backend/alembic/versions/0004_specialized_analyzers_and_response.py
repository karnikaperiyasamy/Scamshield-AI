"""Add specialized analyzer and emergency response tables (Modules 05-11, 15, 17, 24, 26).

Revision ID: 0004_specialized_analyzers
Revises: 0003_scam_journey_tables
Create Date: 2026-11-30 19:38:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0004_specialized_analyzers"
down_revision: Union[str, Sequence[str], None] = "0003_scam_journey_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "qr_scans",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("decoded_payload", sa.Text(), nullable=False),
        sa.Column("payload_type", sa.String(length=32), nullable=False),
        sa.Column("parsed_fields", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("risk_category", sa.String(length=64), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("evidence_strength", sa.String(length=32), nullable=False),
        sa.Column("indicators", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("recommendations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("limitations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_qr_scans_user_id", "qr_scans", ["user_id"])

    op.create_table(
        "payment_screenshot_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("file_sha256", sa.String(length=64), nullable=False),
        sa.Column("image_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("extracted_details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("risk_category", sa.String(length=64), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("indicators", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("limitations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_payment_screenshot_analyses_user_id", "payment_screenshot_analyses", ["user_id"])

    op.create_table(
        "apk_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("file_sha256", sa.String(length=64), nullable=False),
        sa.Column("package_name", sa.String(length=255), nullable=True),
        sa.Column("permissions_found", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("risk_category", sa.String(length=64), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("indicators", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("limitations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_apk_analyses_user_id", "apk_analyses", ["user_id"])

    op.create_table(
        "job_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("company_name", sa.String(length=160), nullable=True),
        sa.Column("recruiter_email", sa.String(length=255), nullable=True),
        sa.Column("website", sa.String(length=255), nullable=True),
        sa.Column("offer_text", sa.Text(), nullable=False),
        sa.Column("risk_category", sa.String(length=64), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("indicators", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("verification_checklist", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_job_analyses_user_id", "job_analyses", ["user_id"])

    op.create_table(
        "loan_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lender_name", sa.String(length=160), nullable=True),
        sa.Column("app_or_website", sa.String(length=255), nullable=True),
        sa.Column("offer_text", sa.Text(), nullable=False),
        sa.Column("risk_category", sa.String(length=64), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("indicators", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("verification_checklist", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_loan_analyses_user_id", "loan_analyses", ["user_id"])

    op.create_table(
        "audio_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=True),
        sa.Column("file_sha256", sa.String(length=64), nullable=True),
        sa.Column("transcript_used", sa.Text(), nullable=False),
        sa.Column("scenario_detected", sa.String(length=64), nullable=False),
        sa.Column("risk_category", sa.String(length=64), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("indicators", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("limitations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_audio_analyses_user_id", "audio_analyses", ["user_id"])

    op.create_table(
        "emergency_cases",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("scenario", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="NEW"),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("amount_lost", sa.String(length=64), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_emergency_cases_user_id", "emergency_cases", ["user_id"])

    op.create_table(
        "recovery_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("emergency_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=48), nullable=False),
        sa.Column("is_completed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_recovery_tasks_case_id", "recovery_tasks", ["case_id"])


def downgrade() -> None:
    op.drop_index("ix_recovery_tasks_case_id", table_name="recovery_tasks")
    op.drop_table("recovery_tasks")
    op.drop_index("ix_emergency_cases_user_id", table_name="emergency_cases")
    op.drop_table("emergency_cases")
    op.drop_index("ix_audio_analyses_user_id", table_name="audio_analyses")
    op.drop_table("audio_analyses")
    op.drop_index("ix_loan_analyses_user_id", table_name="loan_analyses")
    op.drop_table("loan_analyses")
    op.drop_index("ix_job_analyses_user_id", table_name="job_analyses")
    op.drop_table("job_analyses")
    op.drop_index("ix_apk_analyses_user_id", table_name="apk_analyses")
    op.drop_table("apk_analyses")
    op.drop_index("ix_payment_screenshot_analyses_user_id", table_name="payment_screenshot_analyses")
    op.drop_table("payment_screenshot_analyses")
    op.drop_index("ix_qr_scans_user_id", table_name="qr_scans")
    op.drop_table("qr_scans")
