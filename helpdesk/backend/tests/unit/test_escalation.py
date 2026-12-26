"""Escalation uses the existing ReviewDecision contract, with a mandatory target."""
from types import SimpleNamespace
import pytest
from pydantic import ValidationError
from sqlalchemy import make_url

from app.modules.reviews.escalation import EscalationService
from app.schemas.contracts import ReviewDecision
from app.shared.errors import DomainError


@pytest.mark.parametrize('extra', [{'escalation_target': None}, {'escalation_target': ' '}, {'reason': ' '}, {'technician_id': 2}, {'force': True}])
def test_escalation_target_reason_and_no_owner_mutation(extra):
    with pytest.raises(ValidationError):
        ReviewDecision.model_validate({**dict(expected_version=1, action='ESCALATE', escalation_target='IT Manager', reason='Need support'), **extra})


def test_escalation_rejects_main_database():
    with pytest.raises(DomainError):
        EscalationService(SimpleNamespace(url=make_url('mysql+pymysql://u:p@127.0.0.1:3307/helpdesk_dev')), None)
