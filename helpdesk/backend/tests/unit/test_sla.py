"""UTC boundary and stable deadline identity tests independent of persistence."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import make_url

from app.modules.tickets.sla import SlaService, deadline_identity, severity
from app.shared.errors import DomainError

AT = datetime(2026, 11, 13, 12, tzinfo=timezone.utc)


@pytest.mark.parametrize('remaining,expected', [(3600000001, None), (3600000000, 'WARNING'),
    (3599999999, 'WARNING'), (1, 'WARNING'), (0, 'BREACHED'), (-1, 'BREACHED')])
def test_before_exact_after_warning_and_deadline_microseconds(remaining, expected):
    ticket = dict(ticket_status='OPEN', created_at=AT-timedelta(days=1), due_at=AT+timedelta(microseconds=remaining))
    assert severity(ticket, False, AT) == expected


@pytest.mark.parametrize('status', ['OPEN','ASSIGNED','IN_PROGRESS','WAITING_REQUESTER','RESOLVED','CLOSED'])
def test_current_demand_includes_pending_reopen_but_stops_normal_resolution(status):
    ticket = dict(ticket_status=status, created_at=AT-timedelta(days=1), due_at=AT)
    assert severity(ticket, False, AT) == ('BREACHED' if status not in ('RESOLVED','CLOSED') else None)
    assert severity(ticket, True, AT) == 'BREACHED'


def test_deadline_identity_normalizes_utc_offset_microsecond_and_ignores_ticket_versions():
    assert deadline_identity(AT) == deadline_identity(AT.replace(tzinfo=None))
    assert deadline_identity(AT) == deadline_identity(AT.astimezone(timezone(timedelta(hours=7))))
    assert deadline_identity(AT) != deadline_identity(AT+timedelta(microseconds=1))


@pytest.mark.parametrize('due', [None, AT-timedelta(days=2)])
def test_missing_or_invalid_deadline_is_not_warned(due):
    assert severity(dict(ticket_status='OPEN', created_at=AT-timedelta(days=1), due_at=due), False, AT) is None


def test_main_database_and_nonpositive_threshold_rejected_before_connection():
    for database,minutes in [('helpdesk_dev',60),('helpdesk_p5_test_0123456789ab',0)]:
        with pytest.raises(DomainError):
            SlaService(SimpleNamespace(url=make_url('mysql+pymysql://u@127.0.0.1:3307/'+database)),warning_minutes=minutes)
