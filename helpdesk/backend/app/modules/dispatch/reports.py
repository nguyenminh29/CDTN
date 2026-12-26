"""Department aggregate reports from one READ ONLY snapshot, without solver proxies."""
from collections import Counter, defaultdict
from datetime import timedelta

from app.models import now
from app.modules.dispatch import repository
from app.modules.dispatch.schemas import DispatchReport, SlaReport
from app.modules.identity.authorization import principal, require
from app.modules.tickets.sla import WARNING_MINUTES, utc
from app.shared.errors import DomainError


def report_window(as_of, start=None, end=None):
    at = utc(as_of)
    if any(value is not None and value.tzinfo is None for value in (start, end)):
        raise DomainError(422, 'REPORT_WINDOW_REQUIRES_TIMEZONE')
    end = utc(end) if end else at
    start = utc(start) if start else end - timedelta(hours=24)
    if not start < end <= at:
        raise DomainError(422, 'INVALID_REPORT_WINDOW')
    return start, end


def _within(value, start, end):
    return value is not None and start < utc(value) <= end


def _ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def aggregate(data, as_of, start, end, warning_minutes=WARNING_MINUTES):
    """Pure aggregation; caller provides the single-department DB snapshot."""
    pending = {r['ticket_id'] for r in data['reviews'] if r['reason_code'] == 'REOPEN_REQUEST'}
    review_ids = {r['ticket_id'] for r in data['reviews']}
    risk_proxy = {r['ticket_id'] for r in data['reviews'] if r['reason_code'] == 'SLA_RISK'
        and not r['dedupe_key'].startswith('sla-monitor:v1:')}
    by_ticket = defaultdict(list)
    for row in data['assignments']:
        by_ticket[row['ticket_id']].append(row)
    if any(r['department_id'] != 1 for r in data['assignments']):
        raise DomainError(503, 'REPORT_DEPARTMENT_MODEL_UNSUPPORTED')
    created = [t for t in data['tickets'] if _within(t['created_at'], start, end)]
    created_ids = {t['id'] for t in created}
    assigned = [t for t in created if by_ticket[t['id']]]
    first = [by_ticket[t['id']][0] for t in assigned]
    records = [r for r in data['assignments'] if r['ticket_id'] in created_ids]
    sources = Counter(r['source'] for r in records)
    auto_status = Counter((r['run_status'] or 'MISSING_RUN') for r in records if r['source'] == 'AUTO')
    current_owners = {r['ticket_id'] for r in data['assignments'] if r['ended_at'] is None or utc(r['ended_at']) > as_of}
    run_cohort = [r for r in data['runs'] if _within(r['created_at'], start, end)]
    dispatch = dict(creation_cohort=dict(ticket_count=len(created), assigned_ticket_count=len(assigned),
        unassigned_ticket_count=len(created) - len(assigned), assigned_rate=_ratio(len(assigned), len(created)),
        first_assignment_auto_count=sum(r['source'] == 'AUTO' for r in first),
        first_assignment_manual_count=sum(r['source'] == 'MANUAL' for r in first),
        current_owner_ticket_count=len(created_ids & current_owners),
        review_ticket_count=len(created_ids & review_ids),
        queued_ticket_count=sum(t['dispatch_status'] == 'QUEUED' for t in created),
        pending_reopen_ticket_count=len(created_ids & pending)),
        assignment_records=dict(total=len(records), auto=sources['AUTO'], manual=sources['MANUAL'],
            auto_committed=sum(r['source'] == 'AUTO' and r['run_status'] == 'COMMITTED' for r in records),
            auto_uncommitted_or_missing_run=sum(r['source'] == 'AUTO' and r['run_status'] != 'COMMITTED' for r in records)),
        auto_assignment_run_statuses=dict(auto_status),
        run_solver_statuses=dict(Counter(r['solver_status'] for r in run_cohort)),
        run_creation_cohort=dict(Counter(r['run_status'] for r in run_cohort)))

    def valid(t):
        return t['due_at'] is not None and utc(t['due_at']) >= utc(t['created_at'])

    def completed(t):
        return t['id'] not in pending and t['ticket_status'] in ('RESOLVED', 'CLOSED') and t['resolved_at'] is not None and utc(t['resolved_at']) <= as_of

    due = [t for t in data['tickets'] if valid(t) and _within(t['due_at'], start, end)]
    done = [t for t in due if completed(t)]
    late = [t for t in done if utc(t['resolved_at']) > utc(t['due_at'])]
    demand = [t for t in due if not completed(t)]
    missed = len(late) + len(demand)
    lateness = [(utc(t['resolved_at']) - utc(t['due_at'])).total_seconds() / 60 for t in late]
    current = [t for t in data['tickets'] if not completed(t)]
    valid_current = [t for t in current if valid(t)]
    sla = dict(due_cohort=dict(ticket_count=len(due), completed_count=len(done),
        completed_on_time_count=len(done) - len(late), completed_late_count=len(late),
        current_demand_count=len(demand), pending_reopen_count=sum(t['id'] in pending for t in demand),
        review_current_demand_count=sum(t['id'] in review_ids for t in demand),
        queued_current_demand_count=sum(t['dispatch_status'] == 'QUEUED' for t in demand),
        unassigned_current_demand_count=sum(t['id'] not in current_owners for t in demand),
        missed_deadline_count=missed, missed_deadline_rate=_ratio(missed, len(due)),
        on_time_rate=_ratio(len(done) - len(late), len(due)),
        late_completed_mean_minutes=sum(lateness) / len(lateness) if lateness else None,
        late_completed_max_minutes=max(lateness) if lateness else None),
        current_snapshot=dict(current_demand_count=len(current), pending_reopen_count=len(pending),
            near_deadline_count=sum(timedelta(0) < utc(t['due_at']) - as_of <= timedelta(minutes=warning_minutes) for t in valid_current),
            breached_count=sum(utc(t['due_at']) <= as_of for t in valid_current)),
        deadline_coverage=dict(snapshot_ticket_count=len(data['tickets']),
            missing_deadline_count=sum(t['due_at'] is None for t in data['tickets']),
            invalid_deadline_count=sum(t['due_at'] is not None and not valid(t) for t in data['tickets']),
            creation_cohort_missing_deadline_count=sum(t['due_at'] is None for t in created),
            unconfirmed_completion_timestamp_count=sum(t['ticket_status'] in ('RESOLVED', 'CLOSED') and
                (t['resolved_at'] is None or utc(t['resolved_at']) > as_of) for t in data['tickets'])),
        risk_proxy=dict(open_risk_proxy_ticket_count=len(risk_proxy),
            creation_cohort_open_risk_proxy_count=len(risk_proxy & created_ids)))
    return dispatch, sla


def read_report(engine, uid, kind, *, window_start=None, window_end=None, department_id=1,
                warning_minutes=WARNING_MINUTES, clock=now):
    with engine.connect().execution_options(isolation_level='REPEATABLE READ') as c:
        c.exec_driver_sql('SET TRANSACTION READ ONLY')
        c.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
        try:
            at = utc(clock())
            require(principal(c, uid), 'report.read')
            if department_id != 1:
                raise DomainError(403, 'REPORT_SCOPE_FORBIDDEN')
            if type(warning_minutes) is not int or not 1 <= warning_minutes <= 10080:
                raise DomainError(422, 'INVALID_WARNING_MINUTES')
            start, end = report_window(at, window_start, window_end)
            dispatch, sla = aggregate(repository.report_rows(c, at), at, start, end, warning_minutes)
            context = dict(as_of=at, window_start=start, window_end=end, department_id=1,
                measurement_source='APPLICATION_DATABASE', warning_minutes=warning_minutes,
                definitions=dict(window='(window_start, window_end], end<=as_of; default last24h',
                    as_of='Server clock sampled at READ ONLY consistent snapshot start; no historical-state reconstruction',
                    sla='due_at cohort; missed=completed late + current demand, including pending reopen',
                    completed='RESOLVED/CLOSED with resolved_at<=as_of and no pending reopen; exactly due_at is on time',
                    dispatch='created_at cohort; assigned means persisted assignment by as_of, including ended history',
                    records='Assignment row counts may exceed ticket count after reassign; AUTO run status reported separately',
                    risk_proxy='Open non-monitor SLA_RISK cases; separate from measured deadline misses',
                    deadline_coverage='All department tickets created<=as_of; missing/invalid dates are outside due cohort',
                    scope='Single-department v1 registry, department1; no ticket text or INTERNAL projection',
                    quality='Synthetic/development application timestamps; not P9 or enterprise operational evidence'))
            return DispatchReport(**context, **dispatch) if kind == 'dispatch' else SlaReport(**context, **sla)
        finally:
            c.rollback()
