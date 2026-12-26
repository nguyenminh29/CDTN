"""Read-only candidates HTTP adapter, independent of solver/worker execution."""

from app.modules.dispatch.queries import read_candidates
from app.modules.dispatch.schemas import CandidatePage


def install_candidate_reads(app, actor, engine, *, router_factory, dependency, query_parameter):
    # The API composition root supplies HTTP factories; dispatch itself keeps
    # its existing framework-free import boundary.
    router = router_factory(prefix='/api/v1')

    @router.get('/tickets/{tid}/candidates', response_model=CandidatePage)
    def candidates(tid: int, p=dependency(actor), page: int = query_parameter(1, ge=1),
                   page_size: int = query_parameter(20, ge=1, le=100)):
        return read_candidates(engine(), p.id, tid, page=page, page_size=page_size)

    app.include_router(router)


def install_reassignment(app, actor, engine, settings, *, router_factory, dependency,
                         header_parameter, request_type, response_factory):
    from app.modules.dispatch.schemas import Reassign
    from app.modules.dispatch.reassignment import ReassignmentService
    router = router_factory(prefix='/api/v1')

    @router.post('/tickets/{tid}/reassign')
    def reassign(tid: int, payload: Reassign, request: request_type,
                 p=dependency(actor), key: str = header_parameter(alias='Idempotency-Key')):
        status, body = ReassignmentService(engine(), settings).command(p.id, tid, key, payload, request.state.correlation_id)
        return response_factory(status_code=status, content=body)

    app.include_router(router)


def install_manual_assignment(app, actor, engine, settings, *, router_factory, dependency,
                              header_parameter, request_type, response_factory):
    from app.modules.dispatch.schemas import ManualAssign
    from app.modules.dispatch.manual_assignment import ManualAssignmentService
    router = router_factory(prefix='/api/v1')

    @router.post('/tickets/{tid}/manual-assign')
    def manual_assign(tid: int, payload: ManualAssign, request: request_type,
                      p=dependency(actor), key: str = header_parameter(alias='Idempotency-Key')):
        status, body = ManualAssignmentService(engine(), settings).command(p.id, tid, key, payload, request.state.correlation_id)
        return response_factory(status_code=status, content=body)

    app.include_router(router)


def install_report_reads(app, actor, engine, *, router_factory, dependency, query_parameter):
    from datetime import datetime
    from app.modules.dispatch.reports import read_report
    from app.modules.dispatch.schemas import DispatchReport, SlaReport
    router = router_factory(prefix='/api/v1')

    @router.get('/reports/dispatch', response_model=DispatchReport)
    def dispatch_report(p=dependency(actor), window_start: datetime | None = None, window_end: datetime | None = None,
                        department_id: int = 1):
        return read_report(engine(), p.id, 'dispatch', window_start=window_start, window_end=window_end,
            department_id=department_id)

    @router.get('/reports/sla', response_model=SlaReport)
    def sla_report(p=dependency(actor), window_start: datetime | None = None, window_end: datetime | None = None,
                   department_id: int = 1, warning_minutes: int = query_parameter(60, ge=1, le=10080)):
        return read_report(engine(), p.id, 'sla', window_start=window_start, window_end=window_end,
            department_id=department_id, warning_minutes=warning_minutes)

    app.include_router(router)
