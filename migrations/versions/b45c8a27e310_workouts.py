"""Training sessions, independent of journal retention."""

import sqlalchemy as sa
from alembic import op

revision = "b45c8a27e310"
down_revision = "a20664eca3a7"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "workouts",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("minutes", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(1000)),
        sa.Column(
            "entry_id", sa.String(), sa.ForeignKey("entries.id", ondelete="SET NULL")
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("minutes BETWEEN 1 AND 1440", name="workout_duration"),
        sa.CheckConstraint("kind IN ('有氧', '力量', '其他')", name="workout_kind"),
    )
    op.create_index("ix_workouts_day", "workouts", ["day"])
    op.create_index("ix_workouts_entry_id", "workouts", ["entry_id"])


def downgrade():
    op.drop_table("workouts")
