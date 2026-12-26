"""Policy-bound corrections; immutable NLP rows are never written here."""
from datetime import timedelta, timezone
from pydantic_core import to_jsonable_python
from app.modules.tickets import repository
from app.schemas.contracts import EffectiveTicketData, RequiredSkill, effective_fingerprint
from app.schemas.enums import Priority
from app.shared.errors import DomainError

INFORMATION_REASONS = frozenset(('INCOMPLETE_INFO', 'AMBIGUOUS', 'OTHER', 'UNKNOWN_SKILL',
    'TEXT_TOO_LONG', 'POSSIBLE_MULTI_ISSUE', 'URGENCY_CONFLICT', 'LOW_SCORE', 'LOW_MARGIN', 'NLP_ERROR'))
EXCEPTION_REASONS = frozenset(('CRITICAL', 'SLA_RISK', 'SLA_BREACHED'))


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def prepare(ticket, requirements, policy, changes, *, validate, actor_id, at, catalog):
    """Derive fields without trusting client priority, source, validation or hash."""
    supplied = changes.model_dump(exclude_none=True) if changes else {}
    impact, urgency = supplied.get('impact', ticket['impact']), supplied.get('urgency', ticket['urgency'])
    input_changed = impact != ticket['impact'] or urgency != ticket['urgency']
    revision = ticket['input_revision'] + int(input_changed)
    category = supplied.get('category', ticket['category_code'])
    if category is not None and category not in catalog['categories']:
        raise DomainError(422, 'UNKNOWN_CATEGORY')
    selected = changes.required_skills if changes and changes.required_skills is not None else requirements
    changed_category = changes and changes.category is not None and category != ticket['category_code']
    task = policy.tasks.get(policy.category_defaults.get(category))
    if changed_category and changes.required_skills is None:
        selected = task.required_skills if task else ()
    normalized = []
    for skill in selected:
        value = skill.model_dump() if hasattr(skill, 'model_dump') else dict(skill)
        code = value.get('code', value.get('skill_code'))
        if catalog['skills'].get(value['skill_id']) != code:
            raise DomainError(422, 'UNKNOWN_SKILL')
        normalized.append(RequiredSkill(skill_id=value['skill_id'], code=code, min_level=value['min_level'],
            mandatory=value['mandatory'], importance=value['importance'], source='MANUAL',
            evidence=value.get('evidence') or 'Supervisor verified requirement'))
    if len({s.code for s in normalized}) != len(normalized):
        raise DomainError(422, 'DUPLICATE_SKILL')
    # SQL reconstructs requirements by skill_id. Hash exactly that persisted
    # order, independent of the order in which the form added its rows.
    normalized.sort(key=lambda skill: skill.skill_id)
    minutes = supplied.get('estimated_minutes', ticket['estimated_minutes'])
    if changed_category and changes.estimated_minutes is None:
        minutes = task.estimated_minutes if task else None
    priority = policy.priority_matrix[impact][urgency]
    due = utc(ticket['created_at']) + timedelta(minutes=policy.resolution_sla_minutes[priority])
    if ticket['due_at'] is not None:
        due = min(due, utc(ticket['due_at']))
    values = dict(category=category, required_skills=tuple(normalized), impact=impact, urgency=urgency,
        priority=priority, estimated_minutes=minutes, due_at=due, policy_version=policy.version,
        input_revision=revision, row_version=ticket['row_version'] + 1, information_source='NLP_POLICY', validation=None)
    complete = category is not None and category != 'OTHER' and minutes is not None and minutes > 0 and any(s.mandatory for s in normalized)
    digest = effective_fingerprint(to_jsonable_python(values)) if complete else None
    if validate:
        if not complete:
            raise DomainError(422, 'INCOMPLETE_EFFECTIVE_DATA')
        values.update(information_source='MANUAL_VALIDATED', effective_data_hash=digest,
            validation=dict(input_revision=revision, effective_data_hash=digest, validated_by=actor_id, validated_at=utc(at)))
        EffectiveTicketData.model_validate(values)
    fields = dict(impact=impact, urgency=urgency, input_revision=revision,
        category_id=catalog['categories'].get(category), priority=str(priority), priority_rank=list(Priority).index(priority),
        estimated_minutes=minutes, due_at=due.replace(tzinfo=None), effective_data_hash=digest,
        information_source='MANUAL_VALIDATED' if validate else 'MANUAL',
        validated_revision=revision if validate else None, validated_by=actor_id if validate else None,
        validated_at=utc(at).replace(tzinfo=None) if validate else None)
    if input_changed:
        fields['current_analysis_id'] = None
    # Preserve actual remaining/reservation and ownership after assignment.
    if ticket['ticket_status'] == 'OPEN' and supplied:
        fields['remaining_minutes'] = minutes
    return fields, tuple(normalized), input_changed


def persist(c, ticket_id, fields, requirements, at):
    repository.correction_update(c, ticket_id, fields, requirements, at)
