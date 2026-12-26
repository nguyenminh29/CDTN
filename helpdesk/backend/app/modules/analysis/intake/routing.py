from types import SimpleNamespace
from app.schemas.enums import Reason
from . import rules
from .recall import shadow

def original_route(ticket, answers, policy):
    text = ticket["title"] + "\n" + ticket["description"]
    service, symptom = answers["service"], answers["symptom"]
    if rules.has(rules.WIRELESS, service):
        reason = rules.wifi_decision(text, service, symptom)
        task = None if reason else "WIFI_CONNECTION"
    else:
        decision = rules.decide(text, service, symptom)
        reason, task = decision["reason"], decision["task"]
    if reason and reason not in {"CONFIRMATION_NO_ACTIVE_REQUEST", "CONFIRMATION_CONFLICT",
                                  "CONFIRMATION_UNCLEAR", "AMBIGUOUS"}:
        return None, reason
    if task is None and not reason:
        return None, "AMBIGUOUS"
    snapshot = SimpleNamespace(ticket=dict(ticket, intake_answers=answers), policy=policy)
    gate = SimpleNamespace(auto_ready=bool(task and not reason),
        reasons=() if not reason else (Reason.AMBIGUOUS, Reason.INCOMPLETE_INFO))
    selected = shadow(snapshot, SimpleNamespace(intake={"task": task}), gate)
    return selected, None if selected else (reason or "AMBIGUOUS")


from .symptoms import additional

def route(ticket, answers, policy):
    task, reason = original_route(ticket, answers, policy)
    if task is None:
        task = additional(ticket, answers, policy, reason)
    return task, None if task else reason
