"""P5-05 reason classification and safe own-notification contracts."""
from datetime import datetime

import pytest

from app.modules.dispatch.contracts import DispatchFailure
from app.modules.dispatch.queue import RESOURCE_REASONS, classify
from app.modules.notifications.schemas import MarkNotificationsRead
from app.modules.notifications.service import public_notification
from app.modules.reviews.service import RESOURCE_REASONS as REVIEW_RESOURCES


@pytest.mark.parametrize('reason', sorted(RESOURCE_REASONS))
def test_resource_reason_is_retryable_queue_not_information_blocker(reason):
    assert classify((reason,)) == 'QUEUED'
    assert {str(r) for r in RESOURCE_REASONS} == set(REVIEW_RESOURCES)


@pytest.mark.parametrize('reasons', [('SLA_RISK',), ('SLA_BREACHED',), ('NO_CAPACITY','SLA_BREACHED')])
def test_sla_reason_remains_review_required(reasons):
    assert classify(reasons) == 'REVIEW_REQUIRED'


@pytest.mark.parametrize('reasons', [(), ('CRITICAL',), ('NLP_ERROR',), ('SOLVER_UNKNOWN',)])
def test_non_resource_outcome_cannot_be_silently_queued(reasons):
    with pytest.raises((DispatchFailure, ValueError)):
        classify(reasons)


@pytest.mark.parametrize('field', ['user_id','recipient_id','message','read_at','kind'])
def test_mark_read_contract_cannot_mutate_recipient_or_content(field):
    with pytest.raises(ValueError):
        MarkNotificationsRead.model_validate({'notification_ids':[1], field:'forbidden'})


@pytest.mark.parametrize('ids', [[], [0], [-1], list(range(1,102))])
def test_mark_read_ids_are_bounded_and_positive(ids):
    with pytest.raises(ValueError):
        MarkNotificationsRead(notification_ids=ids)


@pytest.mark.parametrize('kind', ['AUTO_ASSIGNED','NO_CAPACITY','INTERNAL secret note'])
def test_public_projection_never_echoes_stored_internal_text(kind):
    output = public_notification(dict(id=1, ticket_id=2, kind=kind,
        message='INTERNAL confidential incident details', created_at=datetime(2026,11,8), read_at=None))
    assert 'INTERNAL' not in output.model_dump_json() and 'confidential' not in output.model_dump_json()
    assert output.created_at.utcoffset().total_seconds() == 0
    assert not {'user_id','event_id','before_after_json','dedupe_key'} & output.model_dump().keys()
