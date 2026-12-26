"""Manual boundary and DTO validation; MySQL tests prove concurrency/resource checks."""
from types import SimpleNamespace
from sqlalchemy import make_url
import pytest

from app.modules.dispatch.manual_assignment import ManualAssignmentService
from app.modules.reviews.service import ReviewService
from app.schemas.contracts import ManualAssign, ReviewDecision
from app.shared.errors import DomainError


@pytest.mark.parametrize('service', [ManualAssignmentService, ReviewService])
@pytest.mark.parametrize('url', ['mysql+pymysql://u:p@127.0.0.1:3307/helpdesk_dev',
    'mysql+pymysql://u:p@localhost:3307/helpdesk_p5_test_123456abcdef', 'sqlite://'])
def test_business_services_reject_main_or_wrong_runtime(service, url):
    with pytest.raises(DomainError):
        service(SimpleNamespace(url=make_url(url)), None)


def test_manual_dto_forbids_owner_force_status_and_blank_audit():
    from pydantic import ValidationError
    for extra in ({'force': True}, {'priority': 'P1_CRITICAL'}, {'ticket_status': 'ASSIGNED'}, {'reason': '  '}):
        with pytest.raises(ValidationError):
            ManualAssign.model_validate({**dict(expected_version=1, technician_id=1, reason='verified'), **extra})


def test_review_dto_separates_question_from_private_reason():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        ReviewDecision(expected_version=1, action='REQUEST_INFO', reason='private', question='public')
