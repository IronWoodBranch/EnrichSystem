"""reading_list

Revision ID: 78e1c7b79ab7
Revises: a20664eca3a7
Create Date: 2026-12-17 01:37:12.501724

"""

from collections.abc import Sequence
from typing import Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "78e1c7b79ab7"
down_revision: str | Sequence[str] | None = "a20664eca3a7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "books",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("total_pages", sa.Integer(), nullable=False),
        sa.Column("current_page", sa.Integer(), nullable=False),
        sa.Column("completed", sa.Boolean(), nullable=False),
        sa.Column("manually_completed", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("started_on", sa.Date(), nullable=False),
        sa.Column("finished_on", sa.Date(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "completed = (finished_on IS NOT NULL) AND (completed OR NOT manually_completed)"
        ),
        sa.CheckConstraint(
            "total_pages > 0 AND current_page BETWEEN 0 AND total_pages"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "reading_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("book_id", sa.String(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("before", sa.JSON(), nullable=False),
        sa.Column("after", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("source IN ('manual', 'entry_confirm')"),
        sa.ForeignKeyConstraint(
            ["book_id"],
            ["books.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_reading_history_book_id"), "reading_history", ["book_id"], unique=False
    )
    op.create_table(
        "reading_sessions",
        sa.Column("book_id", sa.String(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("current_page", sa.Integer(), nullable=False),
        sa.Column("minutes", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("minutes BETWEEN 0 AND 1440 AND current_page >= 0"),
        sa.ForeignKeyConstraint(
            ["book_id"],
            ["books.id"],
        ),
        sa.PrimaryKeyConstraint("book_id", "day"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("reading_sessions")
    op.drop_index(op.f("ix_reading_history_book_id"), table_name="reading_history")
    op.drop_table("reading_history")
    op.drop_table("books")
