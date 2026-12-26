"""Report cohort boundaries and undefined ratios, without implementation-derived oracles."""
from datetime import datetime,timedelta,timezone

import pytest

from app.modules.dispatch.reports import aggregate,report_window
from app.shared.errors import DomainError

AT=datetime(2026,11,13,12,tzinfo=timezone.utc)


def test_empty_denominators_are_null_with_explicit_counts():
    dispatch,sla=aggregate(dict(tickets=[],assignments=[],reviews=[],runs=[]),AT,AT-timedelta(days=1),AT)
    assert dispatch['creation_cohort']['ticket_count']==0 and dispatch['creation_cohort']['assigned_rate'] is None
    assert sla['due_cohort']['ticket_count']==0 and sla['due_cohort']['missed_deadline_rate'] is None
    assert sla['due_cohort']['on_time_rate'] is None


def test_due_window_is_open_start_closed_end_and_pending_excludes_completed():
    start=AT-timedelta(hours=1)
    tickets=[dict(id=i,ticket_status='RESOLVED',dispatch_status='ASSIGNED',created_at=AT-timedelta(days=1),
        due_at=due,resolved_at=due) for i,due in enumerate((start,start+timedelta(microseconds=1),AT),1)]
    reviews=[dict(ticket_id=3,reason_code='REOPEN_REQUEST',dedupe_key='pending')]
    _,sla=aggregate(dict(tickets=tickets,assignments=[],reviews=reviews,runs=[]),AT,start,AT)
    counts=sla['due_cohort']
    assert counts['ticket_count']==2 and counts['completed_on_time_count']==1
    assert counts['current_demand_count']==counts['pending_reopen_count']==counts['missed_deadline_count']==1
    assert counts['completed_count']+counts['current_demand_count']==counts['ticket_count']
    assert counts['missed_deadline_rate']==.5


@pytest.mark.parametrize('start,end',[(AT,AT),(AT-timedelta(hours=1),AT+timedelta(microseconds=1)),
    (AT.replace(tzinfo=None)-timedelta(days=1),AT)])
def test_invalid_future_or_naive_window_is_rejected(start,end):
    with pytest.raises(DomainError):report_window(AT,start,end)


def test_default_window_is_24_hours_ending_at_server_as_of():
    assert report_window(AT)==(AT-timedelta(days=1),AT)
