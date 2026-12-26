"""NLP outside transactions; immutable history and effective data commit atomically."""
from sqlalchemy import select, update
from sqlalchemy.engine import Engine

from app.models import state
from app.modules.analysis import repository
from app.modules.analysis.configuration import analysis_hash
from app.modules.analysis.contracts import AnalysisFailure, AnalysisJob, Outcome, Snapshot
from app.modules.reviews import service as reviews
from app.modules.tickets import analysis as tickets
from app.modules.tickets.audit import event
from app.nlp.policy import evaluate_gate
from app.schemas.configuration import Policy
from app.schemas.enums import Priority, Reason
from app.shared.hashing import canonical_hash


# Compare effective data and validation even if a caller accidentally omits a
# version bump. Owner is checked independently by tickets.protected().
GUARD_FIELDS = ('id', 'input_revision', 'row_version', 'title', 'description', 'impact', 'urgency',
    'ticket_status', 'dispatch_status', 'policy_version_id', 'category_id', 'priority',
    'information_source', 'effective_data_hash', 'validated_revision', 'validated_by',
    'validated_at', 'estimated_minutes', 'remaining_minutes', 'due_at', 'current_analysis_id')


def unchanged(before, after):
    return all(before[key] == after[key] for key in GUARD_FIELDS)


def bound_snapshot(c, job):
    ticket = tickets.snapshot(c, job.ticket_id)
    if ticket is None or ticket['input_revision'] != job.revision:
        return None
    row = tickets.policy(c, ticket['policy_version_id'])
    if row is None:
        raise AnalysisFailure('DATA_INVALID', retryable=False)
    try:
        policy = Policy.model_validate(row['config_json'])
    except ValueError:
        raise AnalysisFailure('DATA_INVALID', retryable=False) from None
    if canonical_hash(row['config_json']) != row['config_hash']:
        raise AnalysisFailure('DATA_INVALID', retryable=False)
    fingerprint = analysis_hash(row['config_hash'])
    if job.dedupe_key != f'nlp:{job.ticket_id}:{job.revision}:{fingerprint}':
        return None
    from app.modules.analysis.intake.repository import get_input
    data=dict(ticket)
    inp=get_input(c,ticket['id'],ticket['input_revision'])
    data.update(intake_answers=inp['answers_json'] if inp else None,intake_input_id=inp['id'] if inp else None)
    return Snapshot(data, row['id'], row['config_hash'], fingerprint, policy)


class AnalysisService:
    def __init__(self, engine: Engine, pipeline):
        self.engine = engine
        self.pipeline = pipeline

    def process(self, job: AnalysisJob, guard):
        with self.engine.connect() as c, c.begin():
            snapshot = bound_snapshot(c, job)
            if snapshot is None:
                return Outcome('SUPERSEDED')
            existing = repository.find(c, job.ticket_id, job.revision, snapshot.config_hash)
            if existing is not None:
                return Outcome('REPLAY', existing['id'])
        result = self.pipeline.run(snapshot)
        with self.engine.begin() as c:
            c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
            current = tickets.snapshot(c, job.ticket_id, lock=True)
            if not guard(c):
                raise AnalysisFailure('LEASE_EXPIRED', retryable=True)
            existing = repository.find(c, job.ticket_id, job.revision, snapshot.config_hash)
            if existing is not None:
                return Outcome('REPLAY', existing['id'])
            if current is None or current['input_revision'] != job.revision:
                return Outcome('SUPERSEDED')
            policy = tickets.policy(c, snapshot.policy_id)
            if (not unchanged(snapshot.ticket, current)
                    or policy is None or policy['config_hash'] != snapshot.policy_hash
                    or canonical_hash(policy['config_json']) != snapshot.policy_hash
                    or analysis_hash(snapshot.policy_hash) != snapshot.config_hash):
                raise AnalysisFailure('SNAPSHOT_STALE', retryable=True)
            analysis_id = repository.append(c, snapshot, result)
            from app.modules.analysis.intake.repository import append as append_intake
            append_intake(c,snapshot,analysis_id,result)
            applied = not tickets.protected(c, current)
            if applied and getattr(result,'intake',{}).get('accepted'):
                reviews.supersede_prior_information(c,current,result.intake,
                    {'id':snapshot.policy_id,'version':snapshot.policy.version,'config_hash':snapshot.policy_hash})
            blockers = reviews.open_blockers(c, job.ticket_id)
            from app.modules.analysis.intake.gate import for_result
            gate = for_result(result,snapshot.policy,external_reasons=tuple(Reason(reason) for reason in blockers))
            # Critical recorded at intake cannot be lowered by a later NLP job.
            critical = current['priority'] == Priority.P1_CRITICAL
            status = 'READY' if gate.auto_ready and not blockers and not critical else 'REVIEW_REQUIRED'
            if applied:
                tickets.apply(c, current, analysis_id, result, status)
            correlation = f'nlp-job:{job.id}'
            eid = event(c, None, 'ANALYZED', correlation, job.ticket_id,
                after={'analysis_id': analysis_id, 'input_revision': job.revision,
                       'config_hash': snapshot.config_hash, 'applied': applied,
                       'dispatch_status': status if applied else current['dispatch_status']},
                source='WORKER')
            if applied:
                reasons = set(gate.reasons)
                if critical:
                    reasons.add(Reason.CRITICAL)
                for reason in sorted(reasons):
                    reviews.ensure(c, job.ticket_id, job.revision, reason,
                        blocker=reason in snapshot.policy.review_blockers, event_id=eid)
                c.execute(update(state).where(state.c.id == 1).values(version=state.c.version + 1))
            return Outcome('COMMITTED', analysis_id, applied)

    def terminal_failure(self, job: AnalysisJob, guard):
        # Recovery hook is called again after a crash until this durable event is
        # committed. It never relies on an in-memory callback being delivered once.
        from app.modules.tickets import repository as ticket_repository
        with self.engine.begin() as c:
            c.execute(select(state).where(state.c.id == 1).with_for_update()).one()
            ticket = tickets.snapshot(c, job.ticket_id, lock=True)
            if not guard(c) or ticket is None:
                return
            correlation = f'nlp-job:{job.id}'
            if ticket_repository.analysis_failure_recorded(c, correlation):
                return
            applicable = ticket['input_revision'] == job.revision
            if applicable:
                policy = tickets.policy(c, ticket['policy_version_id'])
                if policy is not None:
                    expected = analysis_hash(policy['config_hash'])
                    applicable = job.dedupe_key == f'nlp:{job.ticket_id}:{job.revision}:{expected}'
            # A committed analysis followed by lost ACK is success, not NLP_ERROR.
            config_hash = job.dedupe_key.rsplit(':', 1)[-1]
            existing = repository.find(c, job.ticket_id, job.revision, config_hash)
            if existing is not None:
                return Outcome('REPLAY', existing['id'])
            eid = event(c, None, 'ANALYSIS_FAILED', correlation, job.ticket_id,
                after={'input_revision': job.revision, 'superseded': not applicable,
                       'analysis_already_committed': False},
                reason='NLP_ERROR', source='WORKER')
            if applicable:
                tickets.fail(c, ticket)
                reviews.ensure(c, job.ticket_id, job.revision, Reason.NLP_ERROR,
                               blocker=True, event_id=eid)
                c.execute(update(state).where(state.c.id == 1).values(version=state.c.version + 1))
