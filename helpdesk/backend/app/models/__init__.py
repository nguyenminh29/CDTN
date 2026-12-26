"""MySQL persistence model. Ownership is derived solely from active assignments."""
from datetime import datetime, timezone
from sqlalchemy import (MetaData, Table, Column as C, String as S, Text, Integer as I,
    Boolean as B, Float, JSON, ForeignKey as FK, UniqueConstraint as U, CheckConstraint as CK,
    Index, Computed)
from sqlalchemy.dialects.mysql import BIGINT, DATETIME

def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

metadata = MetaData(naming_convention={'fk':'fk_%(table_name)s_%(column_0_name)s',
    'pk':'pk_%(table_name)s','uq':'uq_%(table_name)s_%(column_0_name)s',
    'ix':'ix_%(table_name)s_%(column_0_name)s','ck':'ck_%(table_name)s_%(constraint_name)s'})
ID = BIGINT(unsigned=True)
DT = DATETIME(fsp=6)
def pk(): return C('id', ID, primary_key=True, autoincrement=True)
def ref(name, target, nullable=False, **kw): return C(name, ID, FK(target, ondelete='RESTRICT', **kw), nullable=nullable)
def stamp(name='created_at'): return C(name, DT, nullable=False, default=now)
def table(name, *cols): return Table(name, metadata, *cols, mysql_engine='InnoDB', mysql_charset='utf8mb4', mysql_collate='utf8mb4_0900_ai_ci')

users = table('users', pk(), C('email',S(254),nullable=False,unique=True), C('display_name',S(255),nullable=False),
    C('password_hash',S(255),nullable=False), C('is_active',B,nullable=False,default=True),stamp())
roles = table('roles', C('code',S(32),primary_key=True))
user_roles = table('user_roles',ref('user_id','users.id'),C('role_code',S(32),FK('roles.code'),nullable=False),U('user_id','role_code'))
technicians = table('technicians', pk(),ref('user_id','users.id'), C('department_id',ID,nullable=False,default=1),
    C('available',B,nullable=False,default=True),C('max_active',I,nullable=False),C('capacity_minutes',I,nullable=False),
    C('resource_version',I,nullable=False,default=1),C('availability_json',JSON,nullable=False),U('user_id'),
    CK('max_active >= 0 AND capacity_minutes >= 0 AND resource_version > 0',name='resource_limits'))
skills = table('skills',pk(),C('code',S(64),nullable=False,unique=True),C('name',S(255),nullable=False),C('is_active',B,nullable=False,default=True))
categories = table('categories',pk(),C('code',S(64),nullable=False,unique=True),C('name',S(255),nullable=False),C('is_active',B,nullable=False,default=True))
technician_skills = table('technician_skills',ref('technician_id','technicians.id'),ref('skill_id','skills.id'),
    C('level',I,nullable=False),ref('verified_by','users.id'),C('verified_at',DT,nullable=False),U('technician_id','skill_id'),CK('level BETWEEN 1 AND 5',name='level'))
policies = table('policy_versions',pk(),C('version',S(100),nullable=False,unique=True),C('config_json',JSON,nullable=False),
    C('config_hash',S(64),nullable=False),C('row_version',I,nullable=False,default=1,server_default='1'),C('status',S(16),nullable=False,default='DRAFT'),
    ref('activated_by','users.id',True),C('activated_at',DT),stamp(),CK("status IN ('DRAFT','ACTIVE','RETIRED')",name='status'))
tickets = table('tickets',pk(),C('code',S(40),nullable=False,unique=True),ref('requester_id','users.id'),
    C('title',S(255),nullable=False),C('description',Text,nullable=False),C('impact',S(10),nullable=False),C('urgency',S(10),nullable=False),
    C('input_revision',I,nullable=False,default=1),C('row_version',I,nullable=False,default=1),
    C('ticket_status',S(32),nullable=False,default='OPEN'),C('dispatch_status',S(32),nullable=False,default='PENDING_ANALYSIS'),
    ref('category_id','categories.id',True),C('priority',S(32)),C('priority_rank',I),C('information_source',S(32)),
    ref('policy_version_id','policy_versions.id',True),C('effective_data_hash',S(64)),C('validated_revision',I),
    ref('validated_by','users.id',True),C('validated_at',DT),C('estimated_minutes',I),C('remaining_minutes',I),C('due_at',DT),
    C('solution',Text),C('attempt_no',I,nullable=False,default=1),stamp(),stamp('updated_at'),C('resolved_at',DT),C('closed_at',DT),
    CK('input_revision > 0 AND row_version > 0 AND (remaining_minutes IS NULL OR remaining_minutes >= 0)',name='versions_minutes'),
    CK("ticket_status IN ('OPEN','ASSIGNED','IN_PROGRESS','WAITING_REQUESTER','RESOLVED','CLOSED')",name='status'),
    CK("dispatch_status IN ('PENDING_ANALYSIS','ANALYZING','REVIEW_REQUIRED','READY','QUEUED','ASSIGNED','FINISHED')",name='dispatch_status'),
    Index('ix_ticket_queue','ticket_status','dispatch_status','priority_rank','due_at','id'))
analyses = table('nlp_analyses',pk(),ref('ticket_id','tickets.id'),C('input_revision',I,nullable=False),C('config_hash',S(64),nullable=False),
    C('versions_json',JSON,nullable=False),C('raw_result_json',JSON,nullable=False),stamp('analyzed_at'),U('ticket_id','input_revision','config_hash'))
tickets.append_column(ref('current_analysis_id','nlp_analyses.id',True,use_alter=True))
required_skills = table('ticket_required_skills',ref('ticket_id','tickets.id'),C('input_revision',I,nullable=False),ref('skill_id','skills.id'),
    C('min_level',I,nullable=False),C('mandatory',B,nullable=False),C('importance',Float,nullable=False),C('source',S(32),nullable=False),C('evidence',Text),
    U('ticket_id','skill_id'),CK('min_level BETWEEN 1 AND 5 AND importance > 0',name='skill_requirement'))
runs = table('assignment_runs',C('id',S(36),primary_key=True),C('snapshot_id',S(100),nullable=False),C('dispatch_version',I,nullable=False),
    C('input_hash',S(64),nullable=False),C('input_json',JSON,nullable=False),C('solver_status',S(32),nullable=False),C('run_status',S(32),nullable=False),
    ref('policy_version_id','policy_versions.id'),C('metadata_json',JSON,nullable=False),stamp())
assignments = table('ticket_assignments',pk(),ref('ticket_id','tickets.id'),ref('technician_id','technicians.id'),
    C('source',S(16),nullable=False),ref('assigned_by','users.id',True),C('reason',Text),C('run_id',S(36),FK('assignment_runs.id')),
    ref('policy_version_id','policy_versions.id'),C('input_revision',I,nullable=False),C('resource_version',I,nullable=False),stamp('assigned_at'),
    C('accepted_at',DT),C('ended_at',DT),C('end_reason',S(32)),
    C('active_ticket_id',ID,Computed('CASE WHEN ended_at IS NULL THEN ticket_id ELSE NULL END',persisted=True)),
    U('active_ticket_id',name='uq_active_assignment_ticket'),Index('ix_assignment_tech_active','technician_id','ended_at'),
    Index('ix_assignment_history','ticket_id','assigned_at'),CK("source IN ('AUTO','MANUAL')",name='source'),
    CK("source <> 'MANUAL' OR (assigned_by IS NOT NULL AND reason IS NOT NULL AND CHAR_LENGTH(TRIM(reason)) > 0)",name='manual_audit'))
events = table('ticket_events',pk(),ref('ticket_id','tickets.id',True),ref('actor_id','users.id',True),C('type',S(64),nullable=False),
    C('source',S(32),nullable=False,default='API'),C('before_after_json',JSON,nullable=False),C('reason',Text),
    C('correlation_id',S(64),nullable=False),stamp(),Index('ix_event_history','ticket_id','created_at','id'))
comments = table('ticket_comments',pk(),ref('ticket_id','tickets.id'),ref('author_id','users.id'),C('body',Text,nullable=False),
    C('visibility',S(32),nullable=False),stamp(),CK("visibility IN ('PUBLIC_TO_REQUESTER','INTERNAL')",name='visibility'))
reviews = table('review_cases',pk(),ref('ticket_id','tickets.id'),C('input_revision',I,nullable=False),C('reason_code',S(64),nullable=False),
    C('blocker',B,nullable=False),C('status',S(16),nullable=False,default='OPEN'),C('dedupe_key',S(191),nullable=False,unique=True),
    ref('owner_supervisor_id','users.id',True),C('resolution_json',JSON),stamp(),C('requested_at',DT),C('resolved_at',DT),
    Index('ix_review_queue','status','blocker','ticket_id'))
jobs = table('worker_jobs',pk(),C('type',S(32),nullable=False),ref('entity_id','tickets.id',True),C('input_revision',I),
    C('dedupe_key',S(191),nullable=False,unique=True),C('status',S(16),nullable=False,default='PENDING'),stamp('available_at'),
    C('attempt_count',I,nullable=False,default=0),C('lease_owner',S(64)),C('lease_until',DT),C('last_error',Text),stamp(),C('finished_at',DT),
    CK("status IN ('PENDING','RUNNING','DONE','RETRY','FAILED')",name='status'),Index('ix_job_queue','status','available_at','id'))
notifications = table('notifications',pk(),ref('user_id','users.id'),ref('ticket_id','tickets.id',True),ref('event_id','ticket_events.id'),
    C('kind',S(64),nullable=False),C('message',S(255),nullable=False),C('dedupe_key',S(191),nullable=False,unique=True),C('read_at',DT),stamp(),
    Index('ix_notification_inbox','user_id','read_at','created_at'))
state = table('dispatch_state',C('id',I,primary_key=True,autoincrement=False),C('version',I,nullable=False),stamp('updated_at'),CK('id = 1 AND version > 0',name='singleton'))
idempotency = table('idempotency_records',pk(),ref('user_id','users.id'),C('operation',S(150,collation='utf8mb4_bin'),nullable=False),C('key',S(128,collation='utf8mb4_bin'),nullable=False),
    C('payload_hash',S(64),nullable=False),C('state',S(16),nullable=False),C('response_code',I),C('response_json',JSON),
    stamp(),C('expires_at',DT,nullable=False),U('user_id','operation','key'),Index('ix_idempotency_expiry','expires_at'))



from app.modules.analysis.intake.models import ticket_intake_inputs,intake_assessments
