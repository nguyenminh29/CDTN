"""Reassignment contract and unable state boundaries."""
from types import SimpleNamespace
import pytest
from pydantic import ValidationError
from sqlalchemy import make_url

from app.modules.dispatch.reassignment import ReassignmentService
from app.modules.tickets.service import check_transition
from app.modules.tickets.schemas import UnableTicket
from app.schemas.contracts import Reassign
from app.shared.errors import DomainError


@pytest.mark.parametrize('remaining', [0, -1, 1.5, None])
def test_reassign_requires_positive_integer_confirmed_remaining(remaining):
    with pytest.raises(ValidationError):
        Reassign(expected_version=1, technician_id=1, remaining_minutes=remaining, reason='verified')


@pytest.mark.parametrize('extra', [{'force': True}, {'owner_id': 1}, {'reason': '  '}])
def test_reassign_never_accepts_force_owner_or_empty_reason(extra):
    with pytest.raises(ValidationError):
        Reassign.model_validate({**dict(expected_version=1, technician_id=1, remaining_minutes=25, reason='checked'), **extra})


@pytest.mark.parametrize('status', ['OPEN', 'RESOLVED', 'CLOSED'])
def test_unable_excludes_non_work_states(status):
    with pytest.raises(DomainError):
        check_transition('unable', {'ticket_status': status}, {'accepted_at': None})


@pytest.mark.parametrize('status', ['ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER'])
def test_unable_retains_state_even_before_accept(status):
    check_transition('unable', {'ticket_status': status}, {'accepted_at': None})
    with pytest.raises(ValidationError):
        UnableTicket(expected_version=1, reason=' ')


@pytest.mark.parametrize('url', ['sqlite://', 'mysql+pymysql://u:p@127.0.0.1:3307/helpdesk_dev'])
def test_reassign_guard_rejects_main_and_non_mysql(url):
    with pytest.raises(DomainError):
        ReassignmentService(SimpleNamespace(url=make_url(url)), None)
