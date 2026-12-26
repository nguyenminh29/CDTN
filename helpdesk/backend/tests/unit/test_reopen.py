"""Reopen preserves existing v1 wire types and rejects ambiguous confirmations."""
import pytest
from pydantic import ValidationError

from app.modules.tickets.schemas import ReopenRequest
from app.schemas.contracts import ReviewDecision


@pytest.mark.parametrize('extra',[{'remaining_minutes':30},{'technician_id':1},{'ticket_status':'IN_PROGRESS'}])
def test_requester_cannot_supply_dispatch_decision(extra):
    with pytest.raises(ValidationError):
        ReopenRequest(expected_version=3,reason='Still broken',**extra)


@pytest.mark.parametrize('reason',['','  ',None])
def test_reopen_and_resume_require_reason(reason):
    with pytest.raises(ValidationError):
        ReopenRequest(expected_version=3,reason=reason)
    with pytest.raises(ValidationError):
        ReviewDecision(expected_version=3,action='RESUME_REOPEN',remaining_minutes=30,reason=reason)


@pytest.mark.parametrize('minutes',[None,0,-1,True,'30',1.5])
def test_resume_requires_strict_positive_confirmed_minutes(minutes):
    with pytest.raises(ValidationError):
        ReviewDecision(expected_version=3,action='RESUME_REOPEN',remaining_minutes=minutes,reason='Verified')


def test_resume_cannot_change_effective_data_in_the_same_decision():
    with pytest.raises(ValidationError):
        ReviewDecision(expected_version=3,action='RESUME_REOPEN',remaining_minutes=30,
            reason='Verified',changes={'estimated_minutes':30})
