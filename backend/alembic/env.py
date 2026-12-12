# Alembic loads this file when running a migration or comparing schemas.
from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from src.db.models import Base
from src.db.session import database_url

# Compare the live database schema with the SQLAlchemy model definitions.
target_metadata = Base.metadata

if context.is_offline_mode():
    # Render SQL to stdout for an upgrade requested with --sql.
    context.configure(url=database_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    # Use a separate, short-lived connection for migrations.
    engine = create_engine(database_url(), poolclass=NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        # Track migration revisions in the same transaction as the schema changes.
        with context.begin_transaction():
            context.run_migrations()
