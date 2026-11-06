from alembic import context
from app.core.config import Settings
from app.core.database import Database
from app.models import metadata
config = context.config
if context.is_offline_mode():
    raise RuntimeError('Use real MySQL for migrations')
connection = config.attributes.get('connection')
if connection is not None:
    context.configure(connection=connection, target_metadata=metadata, compare_type=True)
    with context.begin_transaction(): context.run_migrations()
else:
    db = Database(Settings().db_config_path)
    with db.engine.connect() as connection:
        context.configure(connection=connection, target_metadata=metadata, compare_type=True)
        with context.begin_transaction(): context.run_migrations()
    db.close()
