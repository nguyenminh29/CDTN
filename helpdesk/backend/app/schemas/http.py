"""Validated HTTP commands for P4. Derived correction stays in later review commands."""
from datetime import datetime,time
from typing import Annotated, Literal
from zoneinfo import ZoneInfo
from pydantic import Field,model_validator
from app.schemas.contracts import Contract,VersionedCommand,NonEmpty,PositiveInt,NonNegativeInt,UTC,CreateTicket
from app.schemas.enums import Level,Visibility
from app.schemas.configuration import Policy

class Capacity(VersionedCommand):
    capacity_minutes:NonNegativeInt
    max_active:NonNegativeInt
    reason:Annotated[str,Field(min_length=1,max_length=2000)]

class Availability(VersionedCommand):
    available:bool
    timezone:NonEmpty
    weekdays:tuple[Annotated[int,Field(strict=True,ge=0,le=6)],...]
    start:time
    end:time
    leave_from:UTC|None=None
    leave_to:UTC|None=None
    reason:Annotated[str,Field(min_length=1,max_length=2000)]
    @model_validator(mode='after')
    def schedule(self):
        ZoneInfo(self.timezone)
        if len(set(self.weekdays))!=len(self.weekdays) or self.start>=self.end or self.start.tzinfo or self.end.tzinfo:
            raise ValueError('Unique weekdays and one local same-day shift required')
        if (self.leave_from is None)!=(self.leave_to is None) or (self.leave_from and self.leave_to<=self.leave_from):
            raise ValueError('Leave requires an ordered pair of UTC timestamps')
        return self

class VerifiedSkill(Contract):
    skill_id:PositiveInt
    level:Annotated[int,Field(strict=True,ge=1,le=5)]

class SkillUpdate(VersionedCommand):
    skills:tuple[VerifiedSkill,...]
    reason:Annotated[str,Field(min_length=1,max_length=2000)]
    @model_validator(mode='after')
    def unique(self):
        if len({s.skill_id for s in self.skills})!=len(self.skills): raise ValueError('Duplicate skill')
        return self

class PolicyCreate(Contract):
    config:Policy
    reason:Annotated[str,Field(min_length=1,max_length=2000)]

class Activate(VersionedCommand):
    reason:Annotated[str,Field(min_length=1,max_length=2000)]

from app.modules.analysis.intake.contracts import IntakeAnswers

class Supplement(VersionedCommand):
    intake_answers:IntakeAnswers|None=None
    mode:Literal['AUTO','INPUT','COMMENT']='AUTO'
    title:Annotated[str,Field(min_length=1,max_length=255)]|None=None
    description:Annotated[str,Field(min_length=1,max_length=20000)]|None=None
    impact:Level|None=None
    urgency:Level|None=None
    reason:Annotated[str,Field(min_length=1,max_length=2000)]
    @model_validator(mode='after')
    def changed(self):
        if self.intake_answers is None and all(getattr(self,k) is None for k in ('title','description','impact','urgency')): raise ValueError('Input fields required')
        return self

class Comment(Contract):
    body:Annotated[str,Field(min_length=1,max_length=20000)]
    visibility:Visibility=Visibility.PUBLIC_TO_REQUESTER

