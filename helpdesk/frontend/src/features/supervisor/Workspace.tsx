import ResolvedTicketSearch from '../../shared/ui/ResolvedTicketSearch';
import { useCallback, useState } from 'react';
import { Alert, Button, Card, Empty, Layout, Pagination, Select, Space, Table, Tag, Typography } from 'antd';
import { loadReviewCases, loadSupervisorTickets, loadSupervisorWorkload } from '../../api';
import { ApiClient, errorText, usePolling } from '../../shared/api/client';
import TicketStatus from '../../shared/ui/TicketStatus';
import WorkspaceNav from '../../shared/ui/WorkspaceNav';
import Icon from '../../shared/ui/Icon';
import TicketHeading from '../../shared/ui/TicketHeading';
import { useSession } from '../auth/session';
import TicketDetail from './TicketDetail';
import { priorityLabels, timestamp, timezoneLabel, type Review, type SupervisorWorkload, type Ticket } from './contracts';

function Queue({ client, open, reviews }: { client: ApiClient; open: (id: number) => void; reviews: boolean }) {
  const { refreshUser } = useSession();
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState('');
  const load = useCallback(async (signal: AbortSignal) => {
    await refreshUser(signal);
    return reviews ? loadReviewCases(client, page, signal, status) : loadSupervisorTickets(client, page, signal);
  }, [client, page, reviews, status, refreshUser]);
  const query = usePolling(load);
  return <Card className="ticket-list-card" title={reviews ? 'Ticket cần xem xét' : 'Danh sách ticket'} extra={<Button type="text" icon={<Icon name="refresh" size={16} />} onClick={() => void query.refresh()}>Làm mới</Button>}>
    {reviews && <Select aria-label="Lọc trạng thái review" value={status} onChange={value => { setStatus(value); setPage(1); }} style={{ minWidth: 220 }} options={[
      { value: '', label: 'Review đang mở / đang xem xét' }, { value: 'OPEN', label: 'Review mới mở' }, { value: 'IN_REVIEW', label: 'Review đang xem xét' }, { value: 'RESOLVED', label: 'Review đã xử lý' },
    ]} />}
    {query.error != null && <Alert type="error" showIcon message={errorText(query.error)} />}
    <Table<Review | Ticket> rowKey={row => `${'ticket_id' in row ? 'review' : 'ticket'}:${row.id}`} loading={query.loading}
      dataSource={query.error ? [] : query.data?.items || []} pagination={false} scroll={{ x: 900 }} locale={{ emptyText: <Empty description={reviews ? 'Không có review ở bộ lọc này.' : 'Chưa có ticket ở trang này.'} /> }} columns={[
        { title: 'Yêu cầu', render: (_, row) => <Button type="link" className="ticket-link" disabled={query.loading || !!query.error} onClick={() => open('ticket_id' in row ? row.ticket_id : row.id)}><TicketHeading code={row.code} title={row.title} /></Button> },
        { title: 'Trạng thái', render: (_, row) => <TicketStatus perspective="supervisor" ticketStatus={row.ticket_status} dispatchStatus={row.dispatch_status} reviewStatus={'status' in row ? row.status : undefined} /> },
        { title: 'Lý do / blocker', render: (_, row) => 'reason_code' in row ? <Space direction="vertical" size={4}><Tag>{row.reason_code}</Tag><Tag color={row.blocker ? 'red' : 'default'}>{row.blocker ? 'Chặn tự giao' : 'Theo dõi · Không chặn tự giao'}</Tag></Space> : '—' },
        { title: 'Ưu tiên', render: (_, row) => priorityLabels[row.priority || ''] || 'Chưa xác định' }, { title: 'Hạn xử lý', render: (_, row) => timestamp(row.due_at) },
      ]} />
    <Pagination current={page} pageSize={10} total={query.data?.total || 0} showSizeChanger={false} onChange={setPage} showTotal={total => `${total} mục`} />
    {query.data && 'as_of' in query.data && <p className="muted supervisor-snapshot">Hiện trạng lúc {timestamp(query.data.as_of)} · phiên điều phối {query.data.dispatch_version}</p>}
  </Card>;
}

function Workloads({ client }: { client: ApiClient }) {
  const { refreshUser } = useSession();
  const load = useCallback(async (signal: AbortSignal) => { await refreshUser(signal); return loadSupervisorWorkload(client, signal); }, [client, refreshUser]);
  const query = usePolling(load);
  return <Card title="Nguồn lực hiện tại" extra={<Button onClick={() => void query.refresh()}>Làm mới</Button>}>
    {query.error != null && <Alert type="error" showIcon message={errorText(query.error)} />}
    <Table<SupervisorWorkload> rowKey="technician_id" loading={query.loading} dataSource={query.error ? [] : query.data?.items || []} scroll={{ x: 800 }} pagination={false} columns={[
      { title: 'Kỹ thuật viên', render: (_, row) => `#${row.technician_id}` },
      { title: 'Hiện trạng', render: (_, row) => <Tag color={row.overloaded ? 'red' : row.available ? 'green' : 'default'}>{row.overloaded ? 'OVERLOAD · Vượt tải' : row.available ? 'Trong ca · Khả dụng' : 'Chưa khả dụng'}</Tag> },
      { title: 'Tải', render: (_, row) => `${row.workload_minutes} phút` }, { title: 'Dung lượng hiện tại', render: (_, row) => `${row.horizon_minutes} phút` },
      { title: 'Còn lại', render: (_, row) => `${row.residual_minutes} phút` }, { title: 'Đang giữ / giới hạn', render: (_, row) => `${row.active_count}/${row.max_active}` }, { title: 'Slots còn lại', dataIndex: 'slots' },
    ]} /><p className="muted">Nguồn lực tổng hợp theo policy hiện hành. Candidates của từng ticket dùng policy gắn trên ticket đó.</p>
  </Card>;
}

export default function Workspace({ client }: { client: ApiClient }) {
  const [view, setView] = useState<'reviews' | 'tickets' | 'workload' | 'search'>('reviews');
  const [ticketId, setTicketId] = useState<number>();
  const navigate = (next: typeof view) => { setTicketId(undefined); setView(next); window.scrollTo({ top: 0 }); };
  return <Layout className="workspace-layout"><WorkspaceNav label="Giám sát điều phối" selected={view}
    items={[{ key: 'reviews', label: 'Ticket cần xem xét', icon: 'shield' }, { key: 'tickets', label: 'Danh sách ticket', icon: 'ticketNav' }, { key: 'workload', label: 'Nguồn lực', icon: 'users' }, { key: 'search', label: 'Tra cứu cách sửa', icon: 'search' }]}
    onSelect={key => navigate(key as typeof view)} helpTitle="Giám sát theo hiện trạng">
    Review có trạng thái riêng. Ticket thường đủ điều kiện được tự điều phối.
  </WorkspaceNav><Layout.Content className="app-content"><div className="page-heading"><div><span className="eyebrow">GIÁM SÁT ĐIỀU PHỐI</span><Typography.Title level={2}>{view === 'search' ? 'Tra cứu cách sửa' : ticketId ? 'Thông tin phục vụ điều phối' : view === 'reviews' ? 'Theo dõi ngoại lệ' : view === 'workload' ? 'Tải và nguồn lực' : 'Theo dõi toàn bộ ticket'}</Typography.Title><p className="muted">{timezoneLabel} / Tự cập nhật mỗi 5 giây khi màn hình đang mở</p></div></div>
    {view === 'search' ? <ResolvedTicketSearch client={client} /> : ticketId ? <TicketDetail key={ticketId} client={client} id={ticketId} back={() => setTicketId(undefined)} /> : view === 'workload' ? <Workloads client={client} /> : <Queue key={view} client={client} open={setTicketId} reviews={view === 'reviews'} />}
    <footer className="workspace-footer">IT Helpdesk <span>Giám sát và xử lý yêu cầu theo quyền</span></footer>
  </Layout.Content></Layout>;
}
