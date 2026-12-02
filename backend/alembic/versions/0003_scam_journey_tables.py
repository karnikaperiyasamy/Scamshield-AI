"""Add Scam Journey Intelligence tables (Modules 02 & 23).

Revision ID: 0003_scam_journey_tables
Revises: 0002_before_you_act_and_url
Create Date: 2026-11-30 19:26:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0003_scam_journey_tables"
down_revision: Union[str, Sequence[str], None] = "0002_before_you_act_and_url"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "security_incidents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("suspected_category", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="NEW"),
        sa.Column("incident_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("actions_taken", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_security_incidents_user_id", "security_incidents", ["user_id"], unique=False)
    op.create_index(
        "ix_security_incidents_user_created",
        "security_incidents",
        ["user_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "incident_evidence",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("security_incidents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("evidence_type", sa.String(length=32), nullable=False),
        sa.Column("label", sa.String(length=160), nullable=False),
        sa.Column("raw_value", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False, server_default="user_submitted"),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("extracted_indicators", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("linked_scan_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_incident_evidence_incident_id", "incident_evidence", ["incident_id"], unique=False)
    op.create_index("ix_incident_evidence_user_id", "incident_evidence", ["user_id"], unique=False)
    op.create_index(
        "ix_incident_evidence_incident",
        "incident_evidence",
        ["incident_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "threat_relationships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("security_incidents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_evidence_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incident_evidence.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "target_evidence_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incident_evidence.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("relationship_type", sa.String(length=48), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("is_validated", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_threat_relationships_incident_id", "threat_relationships", ["incident_id"], unique=False)
    op.create_index("ix_threat_relationships_incident", "threat_relationships", ["incident_id"], unique=False)

    op.create_table(
        "incident_timeline_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("security_incidents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_type", sa.String(length=48), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("event_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_incident_timeline_events_incident_id", "incident_timeline_events", ["incident_id"], unique=False)
    op.create_index(
        "ix_incident_timeline_incident",
        "incident_timeline_events",
        ["incident_id", "event_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_incident_timeline_incident", table_name="incident_timeline_events")
    op.drop_index("ix_incident_timeline_events_incident_id", table_name="incident_timeline_events")
    op.drop_table("incident_timeline_events")

    op.drop_index("ix_threat_relationships_incident", table_name="threat_relationships")
    op.drop_index("ix_threat_relationships_incident_id", table_name="threat_relationships")
    op.drop_table("threat_relationships")

    op.drop_index("ix_incident_evidence_incident", table_name="incident_evidence")
    op.drop_index("ix_incident_evidence_user_id", table_name="incident_evidence")
    op.drop_index("ix_incident_evidence_incident_id", table_name="incident_evidence")
    op.drop_table("incident_evidence")

    op.drop_index("ix_security_incidents_user_created", table_name="security_incidents")
    op.drop_index("ix_security_incidents_user_id", table_name="security_incidents")
    op.drop_table("security_incidents")
