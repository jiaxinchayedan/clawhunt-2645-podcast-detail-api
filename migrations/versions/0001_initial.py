"""初始表结构：节目、章节、嘉宾、会员企业（桩）、活动/课程/商机（桩）

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-13
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

AUDIT = (
    ("id", sa.String(36), False),
    ("org_id", sa.String(36), False),
    ("site_id", sa.String(36), False),
    ("created_at", sa.DateTime(), False),
    ("created_by", sa.String(36), True),
    ("updated_at", sa.DateTime(), False),
    ("deleted_at", sa.DateTime(), True),
)


def _audit_cols():
    return [sa.Column(name, type_, nullable=nullable) for name, type_, nullable in AUDIT]


def upgrade() -> None:
    op.create_table(
        "podcast_episodes",
        *_audit_cols(),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("subtitle", sa.String(300), nullable=True),
        sa.Column("cover_url", sa.String(500), nullable=True),
        sa.Column("column_name", sa.String(120), nullable=False),
        sa.Column("duration_sec", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("published_at", sa.DateTime(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("summary_md", sa.Text(), nullable=False, server_default=""),
        sa.Column("disclosure", sa.Text(), nullable=True),
        sa.Column("play_mode", sa.String(20), nullable=False, server_default="self_hosted"),
        sa.Column("play_path", sa.String(300), nullable=True),
        sa.Column("external_platform", sa.String(60), nullable=True),
        sa.Column("external_url", sa.String(500), nullable=True),
        sa.Column("external_links", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_podcast_episodes_slug", "podcast_episodes", ["slug"], unique=True)
    op.create_index("ix_podcast_episodes_status", "podcast_episodes", ["status"])

    op.create_table(
        "podcast_chapters",
        *_audit_cols(),
        sa.Column("episode_id", sa.String(36), sa.ForeignKey("podcast_episodes.id"), nullable=False),
        sa.Column("start_sec", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_podcast_chapters_episode_id", "podcast_chapters", ["episode_id"])

    op.create_table(
        "podcast_guests",
        *_audit_cols(),
        sa.Column("episode_id", sa.String(36), sa.ForeignKey("podcast_episodes.id"), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("title", sa.String(200), nullable=True),
        sa.Column("role", sa.String(60), nullable=True),
        sa.Column("company_id", sa.String(36), nullable=True),
        sa.Column("contact_phone", sa.String(40), nullable=True),
        sa.Column("contact_wechat", sa.String(60), nullable=True),
        sa.Column("contact_email", sa.String(120), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_podcast_guests_episode_id", "podcast_guests", ["episode_id"])

    op.create_table(
        "member_companies",
        *_audit_cols(),
        sa.Column("short_name", sa.String(120), nullable=False),
        sa.Column("logo_url", sa.String(500), nullable=True),
        sa.Column("capability_tags", sa.JSON(), nullable=False),
        sa.Column("cert_level", sa.String(40), nullable=True),
        sa.Column("contact_phone", sa.String(40), nullable=True),
        sa.Column("contact_mobile", sa.String(40), nullable=True),
        sa.Column("contact_wechat", sa.String(60), nullable=True),
        sa.Column("contact_email", sa.String(120), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    for table in ("stub_activities", "stub_courses", "stub_deals"):
        extra = []
        if table == "stub_deals":
            # 金额一律以「分」存整数
            extra.append(sa.Column("budget_cents", sa.Integer(), nullable=False, server_default="0"))
        op.create_table(
            table,
            *_audit_cols(),
            sa.Column("title", sa.String(200), nullable=False),
            sa.Column("subtitle", sa.String(300), nullable=True),
            sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
            sa.Column("cover_url", sa.String(500), nullable=True),
            sa.Column("url", sa.String(500), nullable=True),
            *extra,
            sa.PrimaryKeyConstraint("id"),
        )

    # 与 ORM 模型对齐：审计字段与嘉宾企业外键在模型里都声明了 index=True
    for table in (
        "podcast_episodes",
        "podcast_chapters",
        "podcast_guests",
        "member_companies",
        "stub_activities",
        "stub_courses",
        "stub_deals",
    ):
        op.create_index(f"ix_{table}_org_id", table, ["org_id"])
        op.create_index(f"ix_{table}_site_id", table, ["site_id"])
    op.create_index("ix_podcast_guests_company_id", "podcast_guests", ["company_id"])


def downgrade() -> None:
    for table in ("stub_deals", "stub_courses", "stub_activities", "member_companies",
                  "podcast_guests", "podcast_chapters", "podcast_episodes"):
        op.drop_table(table)
