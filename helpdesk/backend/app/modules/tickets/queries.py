"""Public ticket listing; HTTP serialization remains in the API adapter."""
from datetime import timezone
from typing import Any, Mapping

from sqlalchemy.engine import Connection

from app.core.auth import Principal, require, scope
from app.modules.tickets import repository
from app.modules.tickets.schemas import PublicAnalysisJob, PublicReview, PublicReopenRequest, RequesterProgress
from app.schemas.enums import Priority, TicketStatus
from app.modules.tickets.service_filter import ServiceFilter


def public_ticket(t: Mapping[str, Any]) -> dict[str, Any]:
    fields = (
        "id", "code", "requester_id", "title", "description", "impact", "urgency",
        "input_revision", "row_version", "ticket_status", "dispatch_status", "priority",
        "estimated_minutes", "remaining_minutes", "due_at", "solution", "created_at",
        "updated_at", "resolved_at", "closed_at",
    )
    return {k: t[k] for k in fields}


# Explicit publication policy: review reason text stays private except the Own
# pending reopen request selected by ticket/case/author in the repository. No resolution JSON, owner
# account, raw inference, dedupe keys, attempts, leases or technical failures.
PUBLIC_REVIEW_KINDS = {
    'INCOMPLETE_INFO': 'INFORMATION_REQUIRED',
    'LOW_SCORE': 'REVIEW_REQUIRED', 'LOW_MARGIN': 'REVIEW_REQUIRED',
    'OTHER': 'REVIEW_REQUIRED', 'OTHER_CATEGORY': 'REVIEW_REQUIRED',
    'POSSIBLE_MULTI_ISSUE': 'REVIEW_REQUIRED', 'UNKNOWN_SKILL': 'REVIEW_REQUIRED',
    'URGENCY_CONFLICT': 'REVIEW_REQUIRED', 'TEXT_TOO_LONG': 'REVIEW_REQUIRED',
    'NLP_ERROR': 'REVIEW_REQUIRED', 'CRITICAL': 'REVIEW_REQUIRED',
    'CRITICAL_SIGNAL': 'REVIEW_REQUIRED', 'DATA_CHANGED_AFTER_ASSIGNMENT': 'REVIEW_REQUIRED',
    'TECH_UNABLE': 'REVIEW_REQUIRED',
    'NO_SKILL_CANDIDATE': 'WAITING_FOR_RESOURCES', 'NO_AVAILABLE_TECH': 'WAITING_FOR_RESOURCES',
    'NO_CAPACITY': 'WAITING_FOR_RESOURCES', 'DEFERRED_BY_BATCH': 'WAITING_FOR_RESOURCES',
    'SLA_RISK': 'SLA_WARNING', 'SLA_BREACHED': 'SLA_WARNING',
    'REOPEN_REQUEST': 'PENDING_REOPEN',
}
PUBLIC_REVIEW_MESSAGES = {
    'INFORMATION_REQUIRED': 'IT cần thêm thông tin. Vui lòng xem trao đổi công khai.',
    'REVIEW_REQUIRED': 'IT đang xem xét yêu cầu.',
    'WAITING_FOR_RESOURCES': 'Đang chờ nguồn lực phù hợp; hệ thống sẽ kiểm tra lại định kỳ.',
    'SLA_WARNING': 'Yêu cầu cần được IT xem xét về hạn xử lý.',
    'PENDING_REOPEN': 'Chờ xử lý lại. Chưa thể xác nhận đóng yêu cầu.',
}


def requester_progress(c: Connection, p: Principal, t: Mapping[str, Any], owner) -> dict[str, Any] | None:
    if t['requester_id'] != p.id or 'ticket.read_own' not in p.permissions:
        return None
    def utc(value):
        return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value
    job = repository.public_analysis_job(c, t['id'], t['input_revision'])
    public_job = PublicAnalysisJob(input_revision=job['input_revision'], status=job['status'],
        created_at=utc(job['created_at']), finished_at=utc(job['finished_at'])) if job else None
    visible = []
    for row in repository.public_open_reviews(c, t['id'], t['input_revision']):
        kind = PUBLIC_REVIEW_KINDS.get(row['reason_code'])
        if kind is not None:
            visible.append(PublicReview(id=row['id'], kind=kind, status=row['status'],
                message=PUBLIC_REVIEW_MESSAGES[kind], created_at=utc(row['created_at']),
                requested_at=utc(row['requested_at'])))
    pending = any(r.kind == 'PENDING_REOPEN' for r in visible)
    request = repository.public_reopen_request(c, t['id'], p.id) if pending else None
    public_request = PublicReopenRequest(**{**dict(request), 'requested_at': utc(request['requested_at'])}) if request else None
    return RequesterProgress(analysis_job=public_job, reviews=tuple(visible), pending_reopen=pending,
        reopen_request=public_request,
        can_confirm_close=(t['ticket_status'] == 'RESOLVED' and owner is not None and not pending
                           and 'ticket.supplement_own' in p.permissions)).model_dump(mode='json')


def list_tickets(
    c: Connection, p: Principal, page: int = 1, page_size: int = 20,
    status: TicketStatus | None = None, priority: Priority | None = None,
    mine: bool = False, assigned: bool = False, review: bool = False,
    q: str = "", resolved_only: bool = False, service: ServiceFilter | None = None,
) -> dict[str, Any]:
    query = repository.list_query(scope(p), p.id, status, priority, mine, assigned)
    query = repository.with_search(query, q, resolved_only or service is not None)
    if review:
        require(p, "dispatch.review")
        query = repository.with_open_review(query)
    if service is not None:
        total, rows = repository.service_filtered_page(c, query, service, page, page_size)
    else:
        total = repository.count_tickets(c, query)
        rows = repository.ticket_page(c, query, page, page_size)
    return {
        "items": [{**public_ticket(t), 'requester_progress': requester_progress(
            c, p, t, repository.public_assignment(c, t['id']))} for t in rows],
        "total": total, "page": page, "page_size": page_size,
    }


def resolved_team_history(c: Connection, p: Principal, q: str = '',
                          page: int = 1, page_size: int = 20, service: ServiceFilter | None = None) -> dict[str, Any]:
    require(p, 'ticket.search_resolved_team')
    query = repository.resolved_team_history_query(q)
    if service is not None:
        total, rows = repository.service_filtered_page(c, query, service, page, page_size)
    else:
        total = repository.count_tickets(c, query)
        rows = repository.ticket_page(c, query, page, page_size)
    return {'items': [dict(row) for row in rows],
            'total': total, 'page': page, 'page_size': page_size}


def similar_resolved(c: Connection, p: Principal, ticket_id: int, limit: int = 5) -> dict[str, Any]:
    from app.modules.tickets.access import get_ticket
    from app.modules.tickets.similarity import keywords
    require(p, 'ticket.search_resolved_team')
    source = get_ticket(c, p, ticket_id)
    terms = keywords(source['title'], source['description'])
    rows = repository.similar_resolved_rows(c, ticket_id, terms, limit, source)
    return {'items': [dict(row) for row in rows], 'keywords': list(terms), 'method': 'issue_family_whole_tokens_v2'}
