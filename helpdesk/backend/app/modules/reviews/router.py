"""Supervisor queue HTTP adapter; no command or state mutation."""
from typing import Literal

from app.modules.reviews.queries import read_reviews
from app.modules.reviews.schemas import ReviewPage


def install_review_reads(app, actor, engine, *, router_factory, dependency, query_parameter):
    # Framework factories come from the API composition root. Reviews remains
    # importable without FastAPI, preserving the existing module boundary.
    router = router_factory(prefix='/api/v1')

    @router.get('/supervisor/review-cases', response_model=ReviewPage)
    def review_cases(p=dependency(actor), page: int = query_parameter(1, ge=1),
                     page_size: int = query_parameter(20, ge=1, le=100),
                     status: Literal['OPEN', 'IN_REVIEW', 'RESOLVED'] | None = None,
                     ticket_id: int | None = query_parameter(None, ge=1)):
        return read_reviews(engine(), p.id, page=page, page_size=page_size, status=status, ticket_id=ticket_id)

    app.include_router(router)


def install_review_commands(app, actor, engine, settings, *, router_factory, dependency,
                            header_parameter, request_type, response_factory):
    from app.modules.reviews.schemas import ReviewDecision
    from app.modules.reviews.service import ReviewService
    router = router_factory(prefix='/api/v1')

    @router.post('/tickets/{tid}/review-decision')
    def review_decision(tid: int, payload: ReviewDecision, request: request_type,
                        p=dependency(actor), key: str = header_parameter(alias='Idempotency-Key')):
        status, body = ReviewService(engine(), settings).command(p.id, tid, key, payload, request.state.correlation_id)
        return response_factory(status_code=status, content=body)

    app.include_router(router)


def install_escalation(app, actor, engine, settings, *, router_factory, dependency,
                       header_parameter, request_type, response_factory):
    from app.modules.reviews.schemas import ReviewDecision
    from app.modules.reviews.escalation import EscalationService
    router = router_factory(prefix='/api/v1')

    @router.post('/tickets/{tid}/escalate')
    def escalate(tid: int, payload: ReviewDecision, request: request_type,
                 p=dependency(actor), key: str = header_parameter(alias='Idempotency-Key')):
        status, body = EscalationService(engine(), settings).command(p.id, tid, key, payload, request.state.correlation_id)
        return response_factory(status_code=status, content=body)

    app.include_router(router)
