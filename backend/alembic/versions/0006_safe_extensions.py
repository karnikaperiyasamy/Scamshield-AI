"""Additive migration 0006 for Safe Feature Expansion tables (Vault, Guardian Confirmations, Campaigns, Threat Intel, Evaluation, DPDP Privacy).

Revision ID: 0006_safe_extensions
Revises: 0005_platform_ecosystem
Create Date: 2026-12-02 19:25:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0006_safe_extensions"
down_revision: Union[str, Sequence[str], None] = "0005_platform_ecosystem"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "evidence_vault_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("emergency_cases.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("evidence_type", sa.String(length=48), nullable=False),
        sa.Column("content_excerpt", sa.Text(), nullable=False),
        sa.Column("sha256_hash", sa.String(length=64), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=True),
        sa.Column("file_size_bytes", sa.Integer(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verified_intact", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_evidence_vault_items_user_id", "evidence_vault_items", ["user_id"])
    op.create_index("ix_evidence_vault_items_sha256_hash", "evidence_vault_items", ["sha256_hash"])

    op.create_table(
        "guardian_confirmation_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("contact_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trusted_contacts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scenario_title", sa.String(length=160), nullable=False),
        sa.Column("risk_level", sa.String(length=48), nullable=False),
        sa.Column("amount_at_risk", sa.String(length=64), nullable=True),
        sa.Column("confirmation_code", sa.String(length=12), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="PENDING"),
        sa.Column("decision_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_guardian_confirmation_requests_user_id", "guardian_confirmation_requests", ["user_id"])

    op.create_table(
        "scam_campaigns",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False, unique=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("primary_indicator", sa.String(length=255), nullable=False),
        sa.Column("indicator_type", sa.String(length=48), nullable=False),
        sa.Column("report_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.7"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="EMERGING"),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_scam_campaigns_slug", "scam_campaigns", ["slug"], unique=True)

    op.create_table(
        "threat_indicators",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("indicator_value", sa.String(length=255), nullable=False, unique=True),
        sa.Column("indicator_type", sa.String(length=48), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False, server_default="community_weighted"),
        sa.Column("base_score", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("decayed_score", sa.Float(), nullable=False, server_default="50.0"),
        sa.Column("report_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_threat_indicators_indicator_value", "threat_indicators", ["indicator_value"], unique=True)

    op.create_table(
        "detection_evaluations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("message_category", sa.String(length=64), nullable=False),
        sa.Column("expected_label", sa.String(length=48), nullable=True),
        sa.Column("predicted_risk_category", sa.String(length=64), nullable=False),
        sa.Column("predicted_score", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("analysis_method", sa.String(length=32), nullable=False),
        sa.Column("ai_provider_status", sa.String(length=48), nullable=False),
        sa.Column("is_false_positive", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_false_negative", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("pii_redacted_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "user_privacy_preferences",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, nullable=False),
        sa.Column("redact_pii_before_ai", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("auto_delete_scans_days", sa.Integer(), nullable=False, server_default="90"),
        sa.Column("consent_offline_cache", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("consent_guardian_alerts", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("user_privacy_preferences")
    op.drop_table("detection_evaluations")
    op.drop_index("ix_threat_indicators_indicator_value", table_name="threat_indicators")
    op.drop_table("threat_indicators")
    op.drop_index("ix_scam_campaigns_slug", table_name="scam_campaigns")
    op.drop_table("scam_campaigns")
    op.drop_index("ix_guardian_confirmation_requests_user_id", table_name="guardian_confirmation_requests")
    op.drop_table("guardian_confirmation_requests")
    op.drop_index("ix_evidence_vault_items_sha256_hash", table_name="evidence_vault_items")
    op.drop_index("ix_evidence_vault_items_user_id", table_name="evidence_vault_items")
    op.drop_table("evidence_vault_items")
