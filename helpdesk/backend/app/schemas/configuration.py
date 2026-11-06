"""Typed seed configuration. Loading is validation only, not a policy/gate engine."""
import json
from pathlib import Path
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import Field, model_validator

from .contracts import Contract, NonEmpty, NonNegativeInt, PositiveInt, RequiredSkill
from .enums import Category, Level, Priority, Reason, SkillCode


class CategoryEntry(Contract):
    id: PositiveInt
    code: Category
    skills: tuple[SkillCode, ...]


class SkillEntry(Contract):
    id: PositiveInt
    code: SkillCode


class Taxonomy(Contract):
    version: NonEmpty
    source: Literal['prototype_from_doc01_section4']
    categories: tuple[CategoryEntry, ...]
    skills: tuple[SkillEntry, ...]

    @model_validator(mode='after')
    def complete_unique_catalog(self):
        for values in ([c.id for c in self.categories], [c.code for c in self.categories],
                       [s.id for s in self.skills], [s.code for s in self.skills]):
            if len(values) != len(set(values)):
                raise ValueError('duplicate catalog ID or code')
        if {c.code for c in self.categories} != set(Category) or {s.code for s in self.skills} != set(SkillCode):
            raise ValueError('catalog must match the agreed six categories and twelve skills')
        return self


class TaskPolicy(Contract):
    category: Category
    required_skills: Annotated[tuple[RequiredSkill, ...], Field(min_length=1)]
    estimated_minutes: PositiveInt


class SolverConfig(Contract):
    priority_weights: dict[Priority, PositiveInt]
    alpha: NonNegativeInt
    beta: NonNegativeInt
    gamma: NonNegativeInt
    ratio_scale_Q: PositiveInt
    risk_scale_minutes_H: PositiveInt
    risk_threshold: Annotated[int, Field(strict=True, ge=0, le=1000)]
    block_sla_risk: bool
    max_rebuilds_per_wakeup: NonNegativeInt
    time_limit_seconds: Annotated[float, Field(gt=0)]
    search_workers: PositiveInt
    seed: NonNegativeInt
    objective: Literal['M*U+V'] = 'M*U+V'
    M_rule: Literal['bounded_V_max_plus_one'] = 'bounded_V_max_plus_one'
    deadline_hard_constraint: Literal[False] = False


class Policy(Contract):
    version: NonEmpty
    taxonomy_version: NonEmpty
    source: Literal['synthetic_initial_configuration_not_enterprise_policy']
    validation_status: Literal['NOT_VALIDATED']
    organization_timezone: NonEmpty
    priority_matrix: dict[Level, dict[Level, Priority]]
    resolution_sla_minutes: dict[Priority, PositiveInt]
    category_defaults: dict[Category, NonEmpty]
    tasks: dict[str, TaskPolicy]
    horizon_minutes: PositiveInt
    solver: SolverConfig
    nlp_threshold_grid: dict[str, list[float]]
    selected_nlp_thresholds: None = None
    resource_review_non_blockers: tuple[Reason, ...]
    review_blockers: tuple[Reason, ...]
    worker: dict[str, int | list[int]]

    @model_validator(mode='after')
    def closed_policy_shape(self):
        ZoneInfo(self.organization_timezone)
        if set(self.priority_matrix) != set(Level) or any(set(row) != set(Level) for row in self.priority_matrix.values()):
            raise ValueError('impact/urgency matrix must contain all nine cells')
        if set(self.resolution_sla_minutes) != set(Priority):
            raise ValueError('SLA must cover four priorities')
        if set(self.category_defaults) != set(Category) - {Category.OTHER}:
            raise ValueError('five category defaults only; OTHER must not have a default')
        for category, task in self.category_defaults.items():
            if task not in self.tasks or self.tasks[task].category != category:
                raise ValueError('invalid category task default')
        if set(self.solver.priority_weights) != {Priority.P2_HIGH, Priority.P3_MEDIUM, Priority.P4_LOW}:
            raise ValueError('Critical stays outside normal auto objective')
        if set(self.resource_review_non_blockers) & set(self.review_blockers):
            raise ValueError('resource retry must not be blocked by its own review')
        return self


def load_configuration(root: Path):
    taxonomy = Taxonomy.model_validate_json((root / 'taxonomy-v1.json').read_text(encoding='utf-8'))
    policy = Policy.model_validate_json((root / 'policy-v1.json').read_text(encoding='utf-8'))
    if policy.taxonomy_version != taxonomy.version:
        raise ValueError('taxonomy version mismatch')
    skills = {s.code: s.id for s in taxonomy.skills}
    category_skills = {c.code: set(c.skills) for c in taxonomy.categories}
    for task in policy.tasks.values():
        for skill in task.required_skills:
            if skills.get(skill.code) != skill.skill_id or skill.code not in category_skills[task.category]:
                raise ValueError('task skill is not in the matching category catalog')
    return taxonomy, policy
