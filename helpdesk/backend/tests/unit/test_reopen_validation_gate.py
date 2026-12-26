import pytest
from app.modules.reviews.transitions import review_command_allowed

@pytest.mark.parametrize('status', ['OPEN','ASSIGNED','IN_PROGRESS','WAITING_REQUESTER'])
def test_existing_review_states_unchanged(status):
    assert review_command_allowed(status,'VALIDATE',has_owner=False,pending_reopen=False)

def test_pending_reopen_can_validate_existing_data_only():
    assert review_command_allowed('RESOLVED','VALIDATE',has_owner=True,pending_reopen=True)

@pytest.mark.parametrize('action', ['CORRECT','CORRECT_AND_VALIDATE','REQUEST_INFO'])
def test_reopen_cannot_edit_or_request_other_action(action):
    assert not review_command_allowed('RESOLVED',action,has_owner=True,pending_reopen=True)

@pytest.mark.parametrize('status,owner,pending,changes,reasons', [
    ('CLOSED',True,True,None,()), ('RESOLVED',False,True,None,()),
    ('RESOLVED',True,False,None,()), ('RESOLVED',True,True,{},()),
    ('RESOLVED',True,True,None,('REOPEN_REQUEST',))])
def test_reject_invalid_reopen_context(status,owner,pending,changes,reasons):
    assert not review_command_allowed(status,'VALIDATE',has_owner=owner,pending_reopen=pending,
                                      changes=changes,resolved_reasons=reasons)
