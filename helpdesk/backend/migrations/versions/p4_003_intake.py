"""Isolated structured-intake integration extension; historical migrations unchanged."""
from alembic import op
revision='p4_003_intake'
down_revision='p4_002'
branch_labels=None
depends_on=None
def upgrade():
    from app.modules.analysis.intake.models import ticket_intake_inputs,intake_assessments
    ticket_intake_inputs.create(op.get_bind())
    intake_assessments.create(op.get_bind())
def downgrade():
    raise RuntimeError('Restore audited backup; destructive downgrade disabled')
