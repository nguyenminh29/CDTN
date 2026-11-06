"""P4 initial schema. Frozen schema_v1 is migration-owned; never import live models."""
from pathlib import Path
import runpy
from alembic import op
revision = 'p4_001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    metadata = runpy.run_path(str(Path(__file__).resolve().parents[1]/'schema_v1.py'))['metadata']
    # No checkfirst: an unknown existing schema must be audited, never stamped silently.
    metadata.create_all(op.get_bind(), checkfirst=False)

def downgrade():
    raise RuntimeError('Destructive downgrade disabled: restore an audited backup instead')


