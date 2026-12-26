"""Closed DTOs and optimistic projection invariants, independent of MySQL."""
import pytest
from pydantic import ValidationError

from app.modules.identity.administration import CREATE_STATE_HASH, assert_hash, user_projection
from app.modules.identity.schemas import UserCreate, UserUpdate
from app.modules.resources.administration import absent_hash, catalog_projection
from app.modules.resources.schemas import CatalogCreate, CatalogUpdate
from app.shared.errors import DomainError


def account(**kw):
    return dict(id=5, email='user@example.test', display_name='User', is_active=True, password_hash='salted-credential-a', **kw)


def test_user_projection_credential_state_is_private_but_detects_password_only_change():
    row = account()
    first = user_projection(row, ['TECHNICIAN', 'REQUESTER'])
    assert set(first) == {'id', 'email', 'display_name', 'is_active', 'roles', 'state_hash'}
    assert first == user_projection(row, ['REQUESTER', 'TECHNICIAN'])
    row['password_hash'] = 'salted-credential-b'
    assert first['state_hash'] != user_projection(row, ['REQUESTER', 'TECHNICIAN'])['state_hash']
    assert 'salted-credential' not in repr(first)


@pytest.mark.parametrize('field,value', [('email', 'other@example.test'), ('display_name', 'Changed'), ('is_active', False)])
def test_user_hash_covers_every_public_mutable_field(field, value):
    row = account()
    before = user_projection(row, ['REQUESTER'])
    row[field] = value
    assert before['state_hash'] != user_projection(row, ['REQUESTER'])['state_hash']
    assert before['state_hash'] != user_projection(account(), ['TECHNICIAN'])['state_hash']


def test_hash_namespaces_and_stale_conflict():
    assert len({CREATE_STATE_HASH, absent_hash('skills'), absent_hash('categories')}) == 3
    with pytest.raises(DomainError) as error:
        assert_hash('a' * 64, 'b' * 64)
    assert error.value.status == 409


@pytest.mark.parametrize('extra', [{'roles': ['OWNER']}, {'roles': ['REQUESTER', 'REQUESTER']}, {'password': 'short'}, {'email': 'bad'}, {'expected_state_hash': 'invalid'}, {'reason': '  '}, {'password_hash': 'forbidden'}])
def test_user_dto_rejects_invalid_and_unapproved_inputs(extra):
    data = dict(email='user@example.test', display_name=' User ', roles=['REQUESTER'], password='Strong-test-password', expected_state_hash=CREATE_STATE_HASH, reason='Create fixture')
    data.update(extra)
    with pytest.raises(ValidationError):
        UserCreate(**data)


def test_secret_repr_and_optional_update_password():
    data = dict(email='USER@EXAMPLE.TEST', display_name='User', roles=[], is_active=True, expected_state_hash='a' * 64, reason='Update')
    assert UserUpdate(**data).password is None
    assert UserUpdate(**data, password=None).password is None
    value = UserUpdate(**data, password='Strong-test-password')
    assert value.email == 'user@example.test' and 'Strong-test-password' not in repr(value)


@pytest.mark.parametrize('field,value', [('id', 2), ('code', 'OTHER'), ('name', 'Changed'), ('is_active', False)])
def test_catalog_hash_includes_identity_and_state(field, value):
    row = dict(id=1, code='NETWORK', name='Network', is_active=True)
    before = catalog_projection('categories', row)
    row[field] = value
    assert before['state_hash'] != catalog_projection('categories', row)['state_hash']


def test_catalog_update_cannot_rename_code_or_reidentify():
    with pytest.raises(ValidationError):
        CatalogUpdate(name='Name', is_active=True, code='CHANGED', expected_state_hash='a' * 64, reason='No')
    assert not CatalogCreate(id=100, code='FUTURE', name='Future', expected_state_hash=absent_hash('skills'), reason='Draft').is_active
