"""Case-sensitive command keys and explicit policy optimistic version."""
from alembic import op
import sqlalchemy as sa
revision='p4_002'
down_revision='p4_001'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('policy_versions',sa.Column('row_version',sa.Integer(),nullable=False,server_default='1'))
    for column,length in [('operation',150),('key',128)]:
        op.alter_column('idempotency_records',column,existing_type=sa.String(length),type_=sa.String(length,collation='utf8mb4_bin'),existing_nullable=False)

def downgrade():
    raise RuntimeError('Restore audited backup; destructive downgrade disabled')
