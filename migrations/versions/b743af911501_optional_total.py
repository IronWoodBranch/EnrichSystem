"""Allow books without a known length."""

import sqlalchemy as sa
from alembic import op

revision = "b743af911501"
down_revision = "78e1c7b79ab7"
branch_labels = None
depends_on = None


def upgrade():
    # The existing upper bound evaluates to UNKNOWN for a NULL total.
    op.create_check_constraint("books_page_nonnegative", "books", "current_page >= 0")
    op.alter_column("books", "total_pages", existing_type=sa.Integer(), nullable=True)


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS(SELECT 1 FROM books WHERE total_pages IS NULL)")):
        raise RuntimeError("降级前请补齐所有书籍的总页数，包括已移除的书。")
    op.alter_column("books", "total_pages", existing_type=sa.Integer(), nullable=False)
    op.drop_constraint("books_page_nonnegative", "books", type_="check")
