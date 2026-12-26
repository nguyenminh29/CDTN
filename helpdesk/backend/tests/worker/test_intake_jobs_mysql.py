"""Real MySQL lease fencing; rollback-only fault fixture in the approved schema."""
from dataclasses import replace
import uuid
from sqlalchemy import insert,select,update,func,text
from app.models import jobs
from app.worker import job_repository as repository
from backend.tests.integration.test_intake_mysql import db

def test_retry_old_claim_and_duplicate_ack_are_fenced(db):
    kind='INTAKE_VERIFY'
    with db.connect() as c:
        transaction=c.begin()
        try:
            jid=c.execute(insert(jobs).values(type=kind,dedupe_key='intake-lease:'+uuid.uuid4().hex)).inserted_primary_key[0]
            first=repository.claim_next(c,'intake-owner-a',(kind,),30,3)
            assert first.id==jid
            assert not repository.acknowledge(c,replace(first,owner='intake-owner-b'))
            assert repository.fail(c,first,'HANDLER_ERROR',retryable=True,max_attempts=3,backoff=(.001,))
            c.execute(update(jobs).where(jobs.c.id==jid).values(available_at=func.utc_timestamp(6)))
            second=repository.claim_next(c,'intake-owner-a',(kind,),30,3)
            assert second.attempt==first.attempt+1
            assert not repository.acknowledge(c,first)
            assert repository.acknowledge(c,second)
            assert not repository.acknowledge(c,second)
            assert c.execute(select(jobs.c.status).where(jobs.c.id==jid)).scalar_one()=='DONE'
        finally:transaction.rollback()

def test_expired_lease_recovery_does_not_accept_old_attempt(db):
    kind='INTAKE_VERIFY'
    with db.connect() as c:
        transaction=c.begin()
        try:
            jid=c.execute(insert(jobs).values(type=kind,dedupe_key='intake-expired:'+uuid.uuid4().hex)).inserted_primary_key[0]
            first=repository.claim_next(c,'intake-owner',(kind,),30,3)
            c.execute(update(jobs).where(jobs.c.id==jid).values(lease_until=text('UTC_TIMESTAMP(6) - INTERVAL 1 SECOND')))
            assert not repository.heartbeat(c,first,30)
            assert repository.recover_expired(c,(kind,),3)==1
            next_claim=repository.claim_next(c,'intake-owner',(kind,),30,3)
            assert next_claim.attempt==2 and not repository.acknowledge(c,first)
            assert repository.acknowledge(c,next_claim)
        finally:transaction.rollback()
