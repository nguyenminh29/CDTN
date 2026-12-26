import TicketSearchDrawer from '../../shared/ui/TicketSearchDrawer';
import { useCallback, useState } from 'react';
import { Alert, Button, Card, Descriptions, Empty, List, Pagination, Space, Spin, Table, Tag, Typography } from 'antd';
import { loadCandidates, loadComments, loadTicket, loadTicketEvents } from '../../api';
import { ApiClient, ApiError, errorText, usePolling } from '../../shared/api/client';
import TicketStatus from '../../shared/ui/TicketStatus';
import { useSession } from '../auth/session';
import { priorityLabels, timestamp, useSupervisorCommand, type Candidate } from './contracts';
import ReviewForm from './ReviewForm';
import ManualAssignForm from './ManualAssignForm';
import ReassignForm from './ReassignForm';
import EscalationForm from './EscalationForm';
import ResumeReopenForm from './ResumeReopenForm';

export default function TicketDetail({ client, id, back }: { client: ApiClient; id: number; back: () => void }) {
  const { refreshUser, authorityError } = useSession();
  const [page, setPage] = useState(1);
  const [auditPage, setAuditPage] = useState(1);
  const [commentPage, setCommentPage] = useState(1);
  const load = useCallback(async (signal: AbortSignal) => {
    const user = await refreshUser(signal);
    const [candidates, ticket, events, comments] = await Promise.all([loadCandidates(client, id, page, signal), loadTicket(client, id, signal), loadTicketEvents(client, id, auditPage, signal), loadComments(client, id, commentPage, signal)]);
    return { candidates, ticket, events, comments, user };
  }, [client, id, page, auditPage, commentPage, refreshUser]);
  const query = usePolling(load);
  const command = useSupervisorCommand(client, id, query.refresh);
  const [commandMessage, setCommandMessage] = useState('');
  const [formEpoch, setFormEpoch] = useState(0);
  const toolbar = <Space className="detail-toolbar" wrap><Button onClick={back}>← Về danh sách</Button><Button onClick={() => void query.refresh()}>Làm mới</Button><TicketSearchDrawer client={client} /></Space>;
  if (query.error || authorityError) return <>{toolbar}<Alert type="error" showIcon message={errorText(query.error || authorityError)} description="Ẩn dữ liệu cũ đến khi tải lại và xác minh quyền thành công." /></>;
  if (!query.data) return <>{toolbar}<div className="loading-panel" role="status"><Spin /> Đang tải hiện trạng…</div></>;
  const { candidates: snapshot, ticket, events, comments } = query.data;
  const current = snapshot.ticket;
  const pendingReopen = current.ticket_status === 'RESOLVED' && snapshot.review_cases.some(r => r.reason_code === 'REOPEN_REQUEST');
  const checked = !query.loading && !query.error && !authorityError;
  const reviewPermission = query.data.user.permissions.includes('dispatch.review');
  const assignPermission = query.data.user.permissions.includes('dispatch.override');
  const reassignPermission = query.data.user.permissions.includes('dispatch.reassign');
  const retryAllowed = command.pending?.path.endsWith('/manual-assign') ? assignPermission
    : command.pending?.path.endsWith('/reassign') ? reassignPermission : reviewPermission;
  return <>{toolbar}<Card className="ticket-summary"><div className="ticket-summary-heading"><div><span className="ticket-code">{current.code}</span><Typography.Title level={3}>{current.title}</Typography.Title></div><TicketStatus perspective="supervisor" ticketStatus={current.ticket_status} dispatchStatus={current.dispatch_status} pendingReopen={snapshot.gate_reasons.includes('PENDING_REOPEN')} /></div>
    <p className="preserve-text">{current.description}</p><p className="muted">Hiện trạng lúc {timestamp(snapshot.as_of)} · phiên điều phối {snapshot.dispatch_version} · phiên bản ticket {current.row_version}</p>
    <Descriptions size="small" column={{ xs: 1, sm: 2, lg: 3 }} items={[
      { key: 'priority', label: 'Ưu tiên', children: priorityLabels[current.priority || ''] || 'Chưa xác định' },
      { key: 'policy', label: 'Policy của ticket', children: snapshot.policy ? `${snapshot.policy.version} · ${snapshot.policy.status}` : 'Chưa xác định / chưa hợp lệ' },
      { key: 'due', label: 'Hạn xử lý', children: timestamp(current.due_at) }, { key: 'estimate', label: 'Ước lượng', children: current.estimated_minutes == null ? 'Chưa xác định' : `${current.estimated_minutes} phút` },
      { key: 'remaining', label: 'Còn lại', children: current.remaining_minutes == null ? 'Chưa xác định' : `${current.remaining_minutes} phút` },
      { key: 'assignment', label: 'Phân công đã lưu', children: snapshot.assignment ? <Space wrap><Tag>{snapshot.assignment.source}</Tag>{snapshot.assignment.run_status && <Tag>{snapshot.assignment.run_status}</Tag>}<span>Technician #{snapshot.assignment.technician_id}</span></Space> : 'Chưa có assignment hiệu lực' },
    ]} />{ticket.solution && <div className="supervisor-solution"><b>Kết quả xử lý</b><p className="preserve-text">{ticket.solution}</p></div>}
  </Card>{(current.priority === 'P1_CRITICAL' || snapshot.review_cases.some(r => r.reason_code === 'CRITICAL')) && <Alert type="error" showIcon message="CRITICAL · Cần Supervisor quyết định ngoại lệ ngay" description="P1 không vào auto thường. Xác thực dữ liệu rồi giao thủ công với lý do và ghi nhận rủi ro; mọi hard constraint vẫn bắt buộc." />}
  {command.error != null && <Alert type="error" showIcon message={errorText(command.error)} description={command.error instanceof ApiError ? ({
    RISK_ACKNOWLEDGEMENT_REQUIRED: 'Cần ghi nhận Critical/SLA risk trước khi giao.',
    UNRESOLVED_REVIEW_BLOCKERS: 'Còn blocker chưa được giải quyết rõ.',
    MANUAL_VALIDATION_REQUIRED: 'Dữ liệu chưa có validation hợp lệ cho revision/hash/policy hiện tại.',
    REASON_REQUIRES_EXCEPTION_DECISION: 'Critical/SLA hoặc ngoại lệ này cần quyết định đúng loại; xem lại từng reason.',
  } as Record<string, string>)[command.error.code] : undefined} />}
  {commandMessage && <Alert type="success" showIcon message={commandMessage} />}
  {command.pending?.conflict && <Alert type="warning" showIcon message="Thao tác cũ bị chặn. Xem lại hiện trạng và quyền trước khi quyết định mới."
    action={<Space wrap><Button onClick={() => void command.review()} disabled={command.busy}>Tải lại hiện trạng</Button><Button disabled={!checked || !command.reviewReady} onClick={() => { command.acknowledge(); setFormEpoch(value => value + 1); }}>Tôi đã xem lại</Button></Space>} />}
  {command.pending && !command.pending.conflict && <Alert type="info" showIcon message="Giữ nguyên key và nội dung lần gửi trước khi mất phản hồi."
    action={<Button loading={command.busy} disabled={!checked || command.busy || !retryAllowed} onClick={async () => {
      const pending = command.pending!;
      const result = await command.execute(pending.path.split('/').pop()!, JSON.parse(pending.body));
      if (result) { setCommandMessage('Đã nhận kết quả đã chốt của thao tác.'); await query.refresh(); }
    }}>Thử lại thao tác trước</Button>} />}
  {reviewPermission && (['OPEN', 'ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER'].includes(current.ticket_status) || (current.ticket_status === 'RESOLVED' && pendingReopen)) && <ReviewForm key={`review-${id}-${formEpoch}`} snapshot={snapshot} command={command} checked={checked} refresh={query.refresh} />}
  {assignPermission && <ManualAssignForm key={`manual-${id}-${formEpoch}`} snapshot={snapshot} command={command} checked={checked} refresh={query.refresh} />}
  {pendingReopen && <Alert type="warning" showIcon message="Chờ xử lý lại · cần xác nhận phần việc và nguồn lực" description="Bước 1: mở Xem xét và xác thực dữ liệu, xác thực thông tin hiện có. Bước 2: mở Tiếp tục xử lý lại, xác nhận số phút và kiểm tra nguồn lực." />}
  {reviewPermission && pendingReopen && snapshot.assignment
    && <ResumeReopenForm key={`resume-${id}-${formEpoch}`} snapshot={snapshot} command={command} checked={checked} refresh={query.refresh} />}
  {reassignPermission && snapshot.assignment && (pendingReopen || ['ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER'].includes(current.ticket_status))
    && <ReassignForm key={`reassign-${id}-${formEpoch}`} snapshot={snapshot} command={command} checked={checked} refresh={query.refresh} />}
  {reviewPermission && current.ticket_status !== 'CLOSED'
    && <EscalationForm key={`escalate-${id}-${formEpoch}`} snapshot={snapshot} command={command} checked={checked} refresh={query.refresh} />}
  <div className="supervisor-context-grid"><Card title="Dữ liệu hiệu lực"><p>Category: <b>{current.category_code || 'Chưa xác định'}</b></p><p>Nguồn: {current.information_source || 'Chưa xác định'} · đầu vào {current.input_revision}</p>
    {current.required_skills.length ? current.required_skills.map((skill, index) => <p key={index}><Tag>{skill.code} ≥ {skill.min_level}</Tag>{skill.mandatory ? 'Bắt buộc' : 'Bổ trợ'} · {skill.source}{!skill.active && ' · Đã ngừng dùng'}</p>) : <Empty description="Chưa có skill yêu cầu." />}
  </Card><Card title="Phân tích gốc"><p className="muted">Cosine/margin là điểm tương đồng, không phải xác suất đúng.</p>{snapshot.analysis ? <><p>Category gợi ý: <b>{snapshot.analysis.category}</b></p><p>Cosine: {snapshot.analysis.classification_score ?? 'Chưa xác định'} · Margin: {snapshot.analysis.margin ?? 'Chưa xác định'}</p><Space wrap>{snapshot.analysis.flags.map(flag => <Tag key={flag}>{flag}</Tag>)}</Space></> : <Empty description="Chưa có phân tích hiện hành hợp lệ." />}</Card></div>
  <Card title="Gate và review của ticket" className="supervisor-panel">{snapshot.gate_reasons.length ? <Alert type="warning" showIcon message="Ticket chưa đủ điều kiện tự giao tại thời điểm này." description={<Space wrap>{snapshot.gate_reasons.map(reason => <Tag key={reason}>{reason}</Tag>)}</Space>} /> : <Alert type="success" showIcon message="Gate ticket đang mở. Phân công còn phụ thuộc nguồn lực và lượt điều phối." />}
    <List dataSource={snapshot.review_cases} locale={{ emptyText: <Empty description="Không có review đang mở." /> }} renderItem={review => <List.Item><Space wrap><Tag>{review.reason_code}</Tag><TicketStatus reviewStatus={review.status} /><Tag color={review.blocker ? 'red' : 'default'}>{review.blocker ? 'Chặn tự giao' : 'Theo dõi · Không chặn tự giao'}</Tag><span>Đầu vào {review.input_revision}</span></Space></List.Item>} />
  </Card><Card title="Candidates hiện tại" className="supervisor-panel"><p className="muted">Điều kiện nguồn lực theo policy của ticket, lúc {timestamp(snapshot.as_of)}. Đây là thông tin tham khảo; chưa tạo hoặc thay phân công.</p>
    <Table<Candidate> rowKey="technician_id" loading={query.loading} dataSource={snapshot.items} pagination={false} scroll={{ x: 1200 }} locale={{ emptyText: <Empty description="Chưa thể đánh giá candidates với policy hiện tại." /> }} columns={[
      { title: 'Kỹ thuật viên', render: (_, row) => `#${row.technician_id}` },
      { title: 'Điều kiện', render: (_, row) => <Space direction="vertical" size={4}><Tag color={row.resource_eligible ? 'green' : 'red'}>{row.resource_eligible ? 'Đủ nguồn lực' : 'Chưa đủ nguồn lực'}</Tag><Tag>{row.eligible_for_auto ? 'Qua gate ticket' : 'Chưa thể tự giao ticket'}</Tag></Space> },
      { title: 'Exclusion reasons', render: (_, row) => <Space wrap>{row.exclusion_reasons.length ? row.exclusion_reasons.map(reason => <Tag key={reason}>{reason}</Tag>) : 'Không có loại trừ nguồn lực'}</Space> },
      { title: 'Skill / mức', render: (_, row) => <Space wrap>{row.skills.map(skill => <Tag key={skill.code}>{skill.code}: {skill.level}</Tag>)}</Space> },
      { title: 'Ca / nghỉ', render: (_, row) => <><p>{row.available ? 'Khả dụng' : 'Chưa khả dụng'} · {row.availability.timezone}</p><small>{row.availability.start}–{row.availability.end}</small><p>{row.availability.leave_from ? `Nghỉ: ${timestamp(row.availability.leave_from)} → ${timestamp(row.availability.leave_to)}` : 'Không có lịch nghỉ'}</p><small>{row.account_active ? 'Tài khoản hoạt động' : 'Tài khoản vô hiệu'} · {row.technician_role ? 'Có role Technician' : 'Mất role Technician'}</small></> },
      { title: 'Phút / slots', render: (_, row) => <><p>Tải: {row.workload_minutes} phút{row.unknown_remaining && ' · Có remaining chưa xác định'}</p><p>Cửa sổ: {row.horizon_minutes} phút · còn {row.residual_minutes} phút</p><p>Đang giữ: {row.active_count}/{row.max_active} · slots còn {row.slots}</p>{row.overloaded && <Tag color="red">OVERLOAD</Tag>}</> },
    ]} /><Pagination current={page} pageSize={10} total={snapshot.total} showSizeChanger={false} onChange={setPage} />
  </Card><div className="supervisor-context-grid"><Card title="Audit / lịch sử"><List loading={query.loading} dataSource={events.items} locale={{ emptyText: <Empty description="Chưa có event." /> }} renderItem={event => <List.Item><div><Space wrap><Tag>{event.type}</Tag><span>{event.source}</span><span>{timestamp(event.created_at)}</span></Space>{event.reason && <p className="preserve-text">{event.reason}</p>}</div></List.Item>} /><Pagination current={auditPage} pageSize={10} total={events.total} showSizeChanger={false} onChange={setAuditPage} /></Card>
    <Card title="Trao đổi theo quyền"><List loading={query.loading} dataSource={comments.items} locale={{ emptyText: <Empty description="Chưa có trao đổi." /> }} renderItem={comment => <List.Item><div><Tag color={comment.visibility === 'INTERNAL' ? 'orange' : 'blue'}>{comment.visibility === 'INTERNAL' ? 'Nội bộ IT' : 'Công khai với requester'}</Tag><p className="preserve-text">{comment.body}</p><small>{timestamp(comment.created_at)}</small></div></List.Item>} /><Pagination current={commentPage} pageSize={10} total={comments.total} showSizeChanger={false} onChange={setCommentPage} /></Card></div></>;
}

