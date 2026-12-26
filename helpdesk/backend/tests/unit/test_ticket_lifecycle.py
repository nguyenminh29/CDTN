"""Lifecycle source-state matrix and exact start/progress/confirmation contracts."""
import pytest
from sqlalchemy import create_engine

from app.modules.tickets.schemas import (AcceptTicket, ConfirmInformation, RequestInformation,
    ResolveTicket, StartTicket, TicketProgress)
from app.modules.tickets.service import LifecycleService, check_transition
from app.platform.config import Settings
from app.schemas.contracts import ProgressCommand, VersionedCommand
from app.shared.errors import DomainError

STATES = ('OPEN','ASSIGNED','IN_PROGRESS','WAITING_REQUESTER','RESOLVED','CLOSED')
ALLOWED = {'accept':{'ASSIGNED'},'start':{'ASSIGNED'},'progress':{'IN_PROGRESS','WAITING_REQUESTER'},
    'request-info':{'OPEN','IN_PROGRESS'},'resolve':{'IN_PROGRESS'},'confirm-close':{'RESOLVED'},
    'confirm-information':{'WAITING_REQUESTER'}}


@pytest.mark.parametrize('action',list(ALLOWED))
@pytest.mark.parametrize('status',STATES)
def test_transition_matrix(action,status):
    assignment = None if status == 'OPEN' else {'accepted_at':None if action=='accept' else 'accepted'}
    if status in ALLOWED[action]:
        check_transition(action,{'ticket_status':status},assignment)
    else:
        with pytest.raises(DomainError) as error:
            check_transition(action,{'ticket_status':status},assignment)
        assert error.value.status == 409


def test_start_requires_accept_and_accept_is_a_separate_action():
    with pytest.raises(DomainError):check_transition('start',{'ticket_status':'ASSIGNED'},{'accepted_at':None})
    with pytest.raises(DomainError):check_transition('accept',{'ticket_status':'ASSIGNED'},{'accepted_at':'already'})


@pytest.mark.parametrize('reason',['','   ','\t\n',None])
def test_confirm_information_requires_nonblank_reason(reason):
    with pytest.raises(ValueError):ConfirmInformation(expected_version=1,reason=reason)


@pytest.mark.parametrize('version',[0,-1,True,'1'])
def test_expected_version_is_strict_positive_integer(version):
    with pytest.raises(ValueError):ConfirmInformation(expected_version=version,reason='Confirmed with requester')


def test_start_and_progress_contracts_have_no_confirmation_extension():
    assert StartTicket.model_json_schema()['properties'] == VersionedCommand.model_json_schema()['properties']
    assert TicketProgress.model_json_schema()['properties'] == ProgressCommand.model_json_schema()['properties']
    for cls,payload in ((StartTicket,{'expected_version':1}),
                        (TicketProgress,{'expected_version':1,'remaining_minutes':0})):
        with pytest.raises(ValueError):cls.model_validate({**payload,'confirm_information':True})
    assert ConfirmInformation(expected_version=1,reason=' Confirmed ').reason == 'Confirmed'


@pytest.mark.parametrize('payload',[{'expected_version':1,'remaining_minutes':-1},
    {'expected_version':1,'remaining_minutes':True}, {'expected_version':1,'remaining_minutes':'30'}])
def test_progress_rejects_negative_or_noninteger_actual_minutes(payload):
    with pytest.raises(ValueError):TicketProgress.model_validate(payload)


def test_required_solution_and_public_question():
    with pytest.raises(ValueError):ResolveTicket(expected_version=1,solution='  ')
    with pytest.raises(ValueError):RequestInformation(expected_version=1,reason='Need data',question=' ')
    with pytest.raises(ValueError):AcceptTicket(expected_version=1,technician_id=2)


def test_lifecycle_main_database_is_rejected_before_connection():
    engine = create_engine('mysql+pymysql://unused@127.0.0.1:3307/helpdesk_dev')
    try:
        with pytest.raises(DomainError) as error:LifecycleService(engine,Settings(_env_file=None))
        assert error.value.status == 503
    finally:engine.dispose()
