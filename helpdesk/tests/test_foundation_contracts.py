"""Boundary regressions for the handed-off DTOs; no model, solver or DB execution."""
import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.contracts import (AnalysisResult, CommitResult, CreateTicket, DispatchSnapshot,
                                  EffectiveTicketData, Proposal, ReopenRequest, RequiredSkill,
                                  ReviewCase, ReviewDecision)
from app.schemas.configuration import load_configuration

ROOT = Path(__file__).resolve().parents[1]


def snapshot():
    return copy.deepcopy(json.loads((ROOT / 'datasets/scenarios-v1/scenarios.json').read_text(encoding='utf-8'))['cases'][0]['snapshot'])


def analysis():
    return dict(ticket_id=1, input_revision=1, category='NETWORK',
        category_ranking=[dict(code='NETWORK', score=-0.1, supporting_reference_ids=['REF-A']),
                          dict(code='SOFTWARE', score=-0.3, supporting_reference_ids=['REF-B'])],
        classification_score=-0.1, margin=0.2, required_skills=[], flags=[], review_required=True,
        review_reasons=['LOW_SCORE'], versions=dict(model_id='mini', model_revision='e' * 40,
            reference_version='references-v1', rule_version='pending-v1', taxonomy_version='taxonomy-v1',
            preprocess_version='pending-v1', template_version='title-description-v1'), analyzed_at='2026-11-05T02:00:00Z')


@pytest.mark.parametrize('injection', [{'requester_id': 7}, {'technician_id': 2}, {'classification_score': 0.9}, {'priority': 'P1_CRITICAL'}])
def test_requester_cannot_inject_derived_fields(injection):
    with pytest.raises(ValidationError):
        CreateTicket(title='Sự cố', description='Nội dung', impact='LOW', urgency='MEDIUM', **injection)


def test_raw_negative_cosine_is_retained_and_analysis_is_frozen():
    result = AnalysisResult(**analysis())
    assert result.classification_score == -0.1
    with pytest.raises(ValidationError):
        result.margin = 1.0


@pytest.mark.parametrize('change', ['duplicate_category', 'wrong_margin', 'probability', 'one_category_fake_margin'])
def test_rank_or_confidence_misrepresentation_is_rejected(change):
    data = analysis()
    if change == 'duplicate_category':
        data['category_ranking'][1]['code'] = 'NETWORK'
    elif change == 'wrong_margin':
        data['margin'] = 0.8
    elif change == 'probability':
        data['score_type'] = 'probability'
    else:
        data['category_ranking'] = data['category_ranking'][:1]
        data['margin'] = 1.0
    with pytest.raises(ValidationError):
        AnalysisResult(**data)


def test_undefined_margin_is_null_and_reviewed():
    data = analysis(); data['category_ranking'] = data['category_ranking'][:1]; data['margin'] = None
    assert AnalysisResult(**data).review_required


@pytest.mark.parametrize('value', [0, 6, 2.5, True])
def test_skill_levels_are_integer_one_to_five(value):
    with pytest.raises(ValidationError):
        RequiredSkill(skill_id=1, code='NET_BASIC', min_level=value, source='CATEGORY_POLICY')


def test_rule_skill_requires_actual_evidence():
    with pytest.raises(ValidationError):
        RequiredSkill(skill_id=1, code='NET_BASIC', min_level=3, source='RULE')


@pytest.mark.parametrize('timestamp', ['2026-11-05T02:00:00', '2026-11-05T09:00:00+07:00'])
def test_timestamps_must_be_aware_utc(timestamp):
    data = snapshot(); data['as_of'] = timestamp
    with pytest.raises(ValidationError):
        DispatchSnapshot(**data)


def test_existing_ownership_cannot_become_a_decision_variable():
    data = snapshot()
    old = copy.deepcopy(json.loads((ROOT / 'datasets/scenarios-v1/scenarios.json').read_text(encoding='utf-8'))['cases'][1]['snapshot']['existing_assignments'][0])
    old['ticket_id'] = data['tickets'][0]['ticket_id']; data['existing_assignments'] = [old]
    with pytest.raises(ValidationError):
        DispatchSnapshot(**data)


@pytest.mark.parametrize('changed', ['input_revision', 'effective_data_hash'])
def test_manual_validation_binds_revision_and_effective_data(changed):
    data = snapshot()['tickets'][0]['effective']
    data['validation'] = dict(input_revision=1, effective_data_hash=data['effective_data_hash'], validated_by=900, validated_at='2026-11-05T02:00:00Z')
    data['information_source'] = 'MANUAL_VALIDATED'
    data[changed] = 2 if changed == 'input_revision' else 'b' * 64
    with pytest.raises(ValidationError):
        EffectiveTicketData(**data)


def test_resource_review_must_not_block_retry():
    with pytest.raises(ValidationError):
        ReviewCase(ticket_id=1, input_revision=1, reason_code='NO_CAPACITY', blocker=True, status='OPEN', dedupe_key='resource:1')


def test_valid_marker_accepts_then_estimate_edit_invalidates_without_revision_change():
    data = snapshot()['tickets'][0]['effective']
    data['validation'] = dict(input_revision=1, effective_data_hash=data['effective_data_hash'], validated_by=900, validated_at='2026-11-05T02:00:00Z')
    data['information_source'] = 'MANUAL_VALIDATED'
    assert EffectiveTicketData(**data).validation is not None
    data['estimated_minutes'] += 1
    with pytest.raises(ValidationError):
        EffectiveTicketData(**data)


@pytest.mark.parametrize('minutes', [None, 0, -1])
def test_resume_reopen_requires_positive_remaining(minutes):
    with pytest.raises(ValidationError):
        ReviewDecision(expected_version=1, action='RESUME_REOPEN', reason='IT xác nhận', remaining_minutes=minutes)


def test_requester_reopen_cannot_set_its_own_estimate():
    with pytest.raises(ValidationError):
        ReopenRequest(expected_version=1, reason='Chưa giải quyết', remaining_minutes=60)


def test_unknown_solver_cannot_expose_solution_or_report_commit():
    with pytest.raises(ValidationError):
        Proposal(run_id='r', snapshot_id='s', dispatch_version=1, config_hash='a' * 64, proposed_at='2026-11-05T02:00:00Z',
                 algorithm='OR_TOOLS', solver_status='UNKNOWN', solve_ms=1, assignments=[dict(ticket_id=1, technician_id=1)])
    with pytest.raises(ValidationError):
        CommitResult(run_id='r', status='STALE', assignment_ids=[1])


def test_configuration_preserves_policy_and_does_not_activate_thresholds():
    taxonomy, policy = load_configuration(ROOT / 'configs')
    assert len(taxonomy.categories) == 6 and len(taxonomy.skills) == 12
    assert list(policy.solver.priority_weights.values()) == [9, 3, 1]
    assert policy.selected_nlp_thresholds is None
    assert not policy.solver.deadline_hard_constraint
    assert policy.solver.max_rebuilds_per_wakeup == 2
    assert policy.priority_matrix['HIGH']['HIGH'] == 'P1_CRITICAL'
    assert 'OTHER' not in policy.category_defaults
