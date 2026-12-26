"""P0-04 DTOs. Structural checks do not replace policy, authorization or DB checks."""
from datetime import timedelta
import hashlib
import json
from math import isclose
from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from .enums import (Category, DispatchStatus, Level, Priority, Reason, RequirementSource,
                    ReviewAction, ReviewStatus, Role, RunStatus, SkillCode, SolverStatus, TicketStatus, Visibility)

PositiveInt = Annotated[int, Field(strict=True, gt=0)]
NonNegativeInt = Annotated[int, Field(strict=True, ge=0)]
SkillLevel = Annotated[int, Field(strict=True, ge=1, le=5)]
NonEmpty = Annotated[str, Field(min_length=1)]
Hash = Annotated[str, Field(pattern=r'^[a-f0-9]{64}$')]
Cosine = Annotated[float, Field(ge=-1, le=1, allow_inf_nan=False)]


def utc_only(value):
    if value.utcoffset() != timedelta(0):
        raise ValueError('timestamps must be UTC; normalize before constructing the DTO')
    return value


UTC = Annotated[AwareDatetime, AfterValidator(utc_only)]

EFFECTIVE_HASH_FIELDS = ('category', 'required_skills', 'impact', 'urgency', 'priority',
                         'estimated_minutes', 'due_at', 'policy_version', 'input_revision')


def effective_fingerprint(json_data: dict) -> str:
    """Hash normalized JSON effective fields, excluding validation and row bookkeeping."""
    payload = {key: json_data[key] for key in EFFECTIVE_HASH_FIELDS}
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()


class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, str_strip_whitespace=True)


from app.modules.analysis.intake.contracts import IntakeAnswers

class CreateTicket(Contract):
    intake_answers: IntakeAnswers | None = None
    title: Annotated[str, Field(min_length=1, max_length=255)]
    description: Annotated[str, Field(min_length=1, max_length=20000)]
    impact: Level
    urgency: Level


class VersionMetadata(Contract):
    model_id: NonEmpty
    model_revision: Annotated[str, Field(pattern=r'^[a-f0-9]{40}$')]
    reference_version: NonEmpty
    rule_version: NonEmpty
    taxonomy_version: NonEmpty
    preprocess_version: NonEmpty
    template_version: NonEmpty


class AnalysisRequest(Contract):
    ticket_id: PositiveInt
    input_revision: PositiveInt
    title: NonEmpty
    description: NonEmpty
    impact: Level | None
    urgency_reported: Level | None
    locale: Literal['vi-VN'] = 'vi-VN'
    versions: VersionMetadata


class RequiredSkill(Contract):
    skill_id: PositiveInt
    code: SkillCode
    min_level: SkillLevel
    mandatory: bool = True
    importance: Annotated[float, Field(gt=0, allow_inf_nan=False)] = 1.0
    source: RequirementSource
    evidence: NonEmpty | None = None

    @model_validator(mode='after')
    def evidence_for_rule(self):
        if self.source == RequirementSource.RULE and self.evidence is None:
            raise ValueError('RULE requirement needs evidence')
        return self


class CategoryScore(Contract):
    code: Category
    score: Cosine
    supporting_reference_ids: Annotated[tuple[NonEmpty, ...], Field(min_length=1)]


class UrgencySuggestion(Contract):
    value: Level
    source: Literal['RULE'] = 'RULE'
    evidence: NonEmpty


class AnalysisResult(Contract):
    ticket_id: PositiveInt
    input_revision: PositiveInt
    category: Category
    category_ranking: tuple[CategoryScore, ...]
    classification_score: Cosine | None
    score_type: Literal['cosine_max_reference'] = 'cosine_max_reference'
    margin: Annotated[float, Field(ge=0, le=2, allow_inf_nan=False)] | None
    required_skills: tuple[RequiredSkill, ...] = ()
    urgency_suggestion: UrgencySuggestion | None = None
    flags: tuple[Reason, ...] = ()
    review_required: bool
    review_reasons: tuple[Reason, ...] = ()
    versions: VersionMetadata
    analyzed_at: UTC

    @model_validator(mode='after')
    def ranked_category_margin(self):
        ranking = self.category_ranking
        if len({r.code for r in ranking}) != len(ranking):
            raise ValueError('ranking must contain distinct categories, not reference rows')
        if any(a.score < b.score for a, b in zip(ranking, ranking[1:])):
            raise ValueError('ranking must be sorted by raw cosine descending')
        if ranking and (self.classification_score is None or not isclose(self.classification_score, ranking[0].score, abs_tol=1e-8)):
            raise ValueError('classification score must equal top raw cosine')
        if len(ranking) < 2:
            if self.margin is not None or not self.review_required:
                raise ValueError('undefined category margin requires review and null margin')
        elif self.margin is None or not isclose(self.margin, ranking[0].score - ranking[1].score, abs_tol=1e-8):
            raise ValueError('margin must compare top two distinct categories')
        return self


class ValidationMarker(Contract):
    input_revision: PositiveInt
    effective_data_hash: Hash
    validated_by: PositiveInt
    validated_at: UTC


class EffectiveTicketData(Contract):
    """Complete policy output; incomplete tickets cannot use this dispatch DTO."""
    category: Category
    required_skills: Annotated[tuple[RequiredSkill, ...], Field(min_length=1)]
    impact: Level
    urgency: Level
    priority: Priority
    estimated_minutes: PositiveInt
    due_at: UTC
    policy_version: NonEmpty
    input_revision: PositiveInt
    row_version: PositiveInt
    effective_data_hash: Hash
    information_source: Literal['NLP_POLICY', 'MANUAL_VALIDATED', 'STRUCTURED_INTAKE']
    validation: ValidationMarker | None = None

    @model_validator(mode='after')
    def validation_binding(self):
        if self.category == Category.OTHER:
            raise ValueError('OTHER is incomplete for dispatch; keep it in review')
        if len({s.code for s in self.required_skills}) != len(self.required_skills):
            raise ValueError('duplicate required skill')
        if self.effective_data_hash != effective_fingerprint(self.model_dump(mode='json')):
            raise ValueError('effective data fingerprint does not match its fields')
        if self.validation and (self.validation.input_revision != self.input_revision or self.validation.effective_data_hash != self.effective_data_hash):
            raise ValueError('validation is stale for revision or effective data')
        if self.information_source == 'MANUAL_VALIDATED' and self.validation is None:
            raise ValueError('manual effective data needs a validation marker')
        return self


class SkillAssessment(Contract):
    code: SkillCode
    level: SkillLevel
    verified_by: PositiveInt
    verified_at: UTC


class TechnicianResource(Contract):
    technician_id: PositiveInt
    user_id: PositiveInt
    department_id: PositiveInt
    roles: tuple[Role, ...]
    account_active: bool
    available: bool
    on_leave: bool = False
    shift_start: UTC
    shift_end: UTC
    capacity_minutes: NonNegativeInt
    max_active: NonNegativeInt
    resource_version: PositiveInt
    skills: tuple[SkillAssessment, ...]

    @model_validator(mode='after')
    def valid_resource(self):
        if self.shift_end <= self.shift_start:
            raise ValueError('shift end must follow start')
        if len({s.code for s in self.skills}) != len(self.skills):
            raise ValueError('duplicate technician skill')
        return self


class SnapshotTicket(Contract):
    ticket_id: PositiveInt
    created_at: UTC
    ticket_status: Literal[TicketStatus.OPEN] = TicketStatus.OPEN
    dispatch_status: DispatchStatus
    effective: EffectiveTicketData
    review_blockers: tuple[Reason, ...] = ()


class ExistingAssignment(Contract):
    assignment_id: PositiveInt
    ticket_id: PositiveInt
    technician_id: PositiveInt
    ticket_status: TicketStatus
    remaining_minutes: NonNegativeInt
    assigned_at: UTC
    due_at: UTC
    priority: Priority
    pending_reopen: bool = False


class DispatchSnapshot(Contract):
    contract_version: Literal['contract-v1'] = 'contract-v1'
    snapshot_id: NonEmpty
    department_id: PositiveInt
    as_of: UTC
    horizon_end: UTC
    dispatch_version: PositiveInt
    policy_version: NonEmpty
    config_hash: Hash
    tickets: tuple[SnapshotTicket, ...]
    technicians: tuple[TechnicianResource, ...]
    existing_assignments: tuple[ExistingAssignment, ...] = ()

    @model_validator(mode='after')
    def coherent_snapshot(self):
        if self.horizon_end <= self.as_of:
            raise ValueError('horizon must follow as_of')
        for values in ([t.ticket_id for t in self.tickets], [t.technician_id for t in self.technicians],
                       [a.ticket_id for a in self.existing_assignments], [a.assignment_id for a in self.existing_assignments]):
            if len(values) != len(set(values)):
                raise ValueError('duplicate snapshot ID or more than one active owner')
        if {t.ticket_id for t in self.tickets} & {a.ticket_id for a in self.existing_assignments}:
            raise ValueError('existing ownership must stay outside decision tickets')
        tech_ids = {t.technician_id for t in self.technicians}
        if any(a.technician_id not in tech_ids for a in self.existing_assignments):
            raise ValueError('existing owner missing from resource snapshot')
        if any(t.effective.policy_version != self.policy_version for t in self.tickets):
            raise ValueError('ticket policy differs from snapshot policy')
        return self


class ProposedAssignment(Contract):
    ticket_id: PositiveInt
    technician_id: PositiveInt


class Unassigned(Contract):
    ticket_id: PositiveInt
    reasons: Annotated[tuple[Reason, ...], Field(min_length=1)]


class Proposal(Contract):
    run_id: NonEmpty
    snapshot_id: NonEmpty
    dispatch_version: PositiveInt
    config_hash: Hash
    proposed_at: UTC
    algorithm: Literal['OR_TOOLS', 'RANDOM', 'ROUND_ROBIN', 'LEAST_WORKLOAD', 'SKILL_FIRST']
    solver_status: SolverStatus
    run_status: Literal[RunStatus.COMPUTED] = RunStatus.COMPUTED
    assignments: tuple[ProposedAssignment, ...] = ()
    unassigned: tuple[Unassigned, ...] = ()
    weighted_unassigned_U: NonNegativeInt | None = None
    secondary_cost_V: NonNegativeInt | None = None
    objective_M: PositiveInt | None = None
    objective: NonNegativeInt | None = None
    best_bound: Annotated[float, Field(allow_inf_nan=False)] | None = None
    solve_ms: Annotated[float, Field(ge=0, allow_inf_nan=False)]

    @model_validator(mode='after')
    def no_nonexistent_solution(self):
        usable = self.solver_status in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE)
        if self.algorithm == 'OR_TOOLS' and self.solver_status == SolverStatus.NOT_APPLICABLE:
            raise ValueError('OR-Tools requires a real solver status')
        if self.algorithm != 'OR_TOOLS' and self.solver_status != SolverStatus.NOT_APPLICABLE:
            raise ValueError('baseline has no CP-SAT status')
        if self.algorithm == 'OR_TOOLS' and not usable and (self.assignments or any(v is not None for v in (self.objective, self.weighted_unassigned_U, self.secondary_cost_V))):
            raise ValueError('cannot read a solution for this solver status')
        ids = [a.ticket_id for a in self.assignments] + [u.ticket_id for u in self.unassigned]
        if len(ids) != len(set(ids)):
            raise ValueError('ticket assigned twice or also unassigned')
        return self


class CommitResult(Contract):
    run_id: NonEmpty
    status: Literal[RunStatus.COMMITTED, RunStatus.STALE, RunStatus.REJECTED]
    assignment_ids: tuple[PositiveInt, ...] = ()
    ticket_ids: tuple[PositiveInt, ...] = ()
    reasons: tuple[Reason, ...] = ()

    @model_validator(mode='after')
    def no_owner_on_failure(self):
        if self.status != RunStatus.COMMITTED and self.assignment_ids:
            raise ValueError('failed commit must not report new persisted assignments')
        return self


class CommandContext(Contract):
    actor_id: PositiveInt
    operation: NonEmpty
    resource_id: NonEmpty
    idempotency_key: Annotated[str, Field(min_length=1, max_length=128)]
    payload_hash: Hash


class VersionedCommand(Contract):
    expected_version: PositiveInt


class ReasonedCommand(VersionedCommand):
    reason: NonEmpty


class Correction(Contract):
    category: Category | None = None
    required_skills: Annotated[tuple[RequiredSkill, ...], Field(min_length=1)] | None = None
    impact: Level | None = None
    urgency: Level | None = None
    estimated_minutes: PositiveInt | None = None


class ReviewDecision(ReasonedCommand):
    action: ReviewAction
    changes: Correction | None = None
    remaining_minutes: PositiveInt | None = None
    escalation_target: NonEmpty | None = None
    resolved_reasons: tuple[Reason, ...] = ()

    @model_validator(mode='after')
    def action_payload(self):
        if self.action in (ReviewAction.CORRECT, ReviewAction.CORRECT_AND_VALIDATE):
            if self.changes is None or not any(v is not None for v in self.changes.model_dump().values()):
                raise ValueError('correction requires changes')
        elif self.changes is not None:
            raise ValueError('changes only belong to a correction action')
        if (self.action == ReviewAction.RESUME_REOPEN) != (self.remaining_minutes is not None):
            raise ValueError('RESUME_REOPEN requires positive remaining; other actions must omit it')
        if self.action == ReviewAction.ESCALATE and not self.escalation_target:
            raise ValueError('escalation requires target')
        return self


class ReopenRequest(ReasonedCommand):
    pass


class ManualAssign(ReasonedCommand):
    technician_id: PositiveInt
    risk_acknowledged: bool = False


class Reassign(ManualAssign):
    remaining_minutes: PositiveInt


class ProgressCommand(VersionedCommand):
    remaining_minutes: NonNegativeInt
    note: NonEmpty | None = None


class ResolveCommand(VersionedCommand):
    solution: NonEmpty


class CommentCommand(Contract):
    body: NonEmpty
    visibility: Visibility


class ReviewCase(Contract):
    ticket_id: PositiveInt
    input_revision: PositiveInt
    reason_code: Reason
    blocker: bool
    status: ReviewStatus
    dedupe_key: NonEmpty
    owner_supervisor_id: PositiveInt | None = None

    @model_validator(mode='after')
    def resource_review_never_blocks_retry(self):
        if self.reason_code in (Reason.NO_SKILL_CANDIDATE, Reason.NO_AVAILABLE_TECH, Reason.NO_CAPACITY,
                                 Reason.NO_ACTIVE_SLOT, Reason.DEFERRED_BY_BATCH) and self.blocker:
            raise ValueError('resource review is supervisory and must not block retry')
        return self


class ErrorDetail(Contract):
    code: NonEmpty
    message: NonEmpty
    reasons: tuple[Reason, ...] = ()
    correlation_id: NonEmpty


class ErrorEnvelope(Contract):
    error: ErrorDetail
