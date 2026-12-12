"""Create or adopt the prediction history table."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

# This first revision has no parent.
revision = "0001_predictions"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create the table on a new database and reuse it on upgrades.
    op.create_table(
        "predictions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("year", sa.Integer()),
        sa.Column("mileage_km", sa.Integer()),
        sa.Column("price_inr", sa.BigInteger(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("car_details", JSONB()),
        if_not_exists=True,
    )
    # Upgrade early databases that stored only a model year and mileage.
    op.add_column("predictions", sa.Column("car_details", JSONB()), if_not_exists=True)
    op.alter_column("predictions", "year", nullable=True)
    op.alter_column("predictions", "mileage_km", nullable=True)


def downgrade() -> None:
    # A rollback of this baseline leaves the adopted table and its history in place.
    pass
