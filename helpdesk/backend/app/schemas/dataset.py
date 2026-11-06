"""Annotation and development scenario formats, separate from runtime NLP outputs."""
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .contracts import (Contract, DispatchSnapshot, NonEmpty, PositiveInt, RequiredSkill,
                        UTC)
from .enums import Category, Level, Priority, Reason


class TicketInput(Contract):
    ticket_sample_id: NonEmpty
    incident_group_id: NonEmpty
    family_id: NonEmpty
    split: Literal['dev', 'validation', 'test']
    title: NonEmpty
    description: NonEmpty
    impact: Level | None
    urgency_reported: Level | None
    created_at: UTC
    source: Literal['author_created_synthetic'] = 'author_created_synthetic'


class Annotation(Contract):
    ticket_sample_id: NonEmpty
    incident_group_id: NonEmpty
    gold_category: Category | None
    gold_required_skills: tuple[RequiredSkill, ...]
    gold_review_reasons: tuple[Reason, ...]
    critical_label: bool
    gold_priority: Priority | None
    estimated_minutes: PositiveInt | None
    due_at: UTC | None
    policy_version: NonEmpty
    annotation_evidence: NonEmpty
    annotator: Literal['codex_assistant_synthetic'] = 'codex_assistant_synthetic'
    rubric_version: Literal['rubric-v1'] = 'rubric-v1'
    label_status: Literal['PROTOTYPE_SINGLE_ANNOTATOR'] = 'PROTOTYPE_SINGLE_ANNOTATOR'

    @model_validator(mode='after')
    def uncertainty_is_not_certainty(self):
        if self.gold_category in (None, Category.OTHER) and not self.gold_review_reasons:
            raise ValueError('uncertain/out-of-scope category must request review')
        if self.gold_category in (None, Category.OTHER) and self.gold_required_skills:
            raise ValueError('do not invent requirements for ambiguous or OTHER input')
        if self.gold_category not in (None, Category.OTHER) and not self.gold_required_skills:
            raise ValueError('known category needs an explicit prototype skill requirement')
        if self.critical_label and Reason.CRITICAL not in self.gold_review_reasons:
            raise ValueError('Critical must require review')
        return self


class ScenarioExpected(Contract):
    stage: Literal['dispatch', 'review', 'command', 'commit']
    description: NonEmpty
    assignments: tuple[tuple[PositiveInt, PositiveInt], ...] | None = None
    assigned_count: Annotated[int, Field(strict=True, ge=0)] | None = None
    must_remain_unassigned: tuple[PositiveInt, ...] = ()
    preserved_owners: tuple[tuple[PositiveInt, PositiveInt], ...] = ()
    reasons: tuple[Reason, ...] = ()
    must_reject: bool = False
    must_retry: bool = False


class DevelopmentScenario(Contract):
    scenario_id: NonEmpty
    covers: Annotated[tuple[NonEmpty, ...], Field(min_length=1)]
    purpose: Literal['development_fixture_not_experiment_result'] = 'development_fixture_not_experiment_result'
    snapshot: DispatchSnapshot
    mutation: dict | None = None
    expected: ScenarioExpected
