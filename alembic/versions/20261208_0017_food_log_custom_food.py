"""Keep personal-food identity for diary images without changing nutrition snapshots."""

from alembic import op
import sqlalchemy as sa

revision = "20261208_0017"
down_revision = "20261119_0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("food_logs") as batch:
        batch.add_column(sa.Column("custom_food_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_food_logs_custom_food_id", "user_foods",
                                 ["custom_food_id"], ["id"], ondelete="SET NULL")
    # Legacy personal/AI/manual logs have no reliable source ID. Never guess by name.


def downgrade() -> None:
    with op.batch_alter_table("food_logs") as batch:
        batch.drop_constraint("fk_food_logs_custom_food_id", type_="foreignkey")
        batch.drop_column("custom_food_id")
