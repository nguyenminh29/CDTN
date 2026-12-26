import ResolvedTicketSearch from '../../shared/ui/ResolvedTicketSearch';
import { useCallback, useState } from 'react';
import { Alert, Button, Card, Empty, Layout, Pagination, Space, Table, Tag, Typography } from 'antd';
import { loadAssignedTickets, loadOwnWorkload } from '../../api';
import { useSession } from '../auth/session';
import { ApiClient, errorText, usePolling } from '../../shared/api/client';
import TicketDetail from './TicketDetail';
import { priorityLabels, technicianLabels, timestamp, timezoneLabel, type Ticket, type User } from './contracts';
import TicketStatus from '../../shared/ui/TicketStatus';
import WorkspaceNav from '../../shared/ui/WorkspaceNav';
import Icon from '../../shared/ui/Icon';
import TicketHeading from '../../shared/ui/TicketHeading';

function AssignedList({ client, user, open }: { client: ApiClient; user: User; open: (id: number) => void }) {
  const { refreshUser } = useSession();
  const [page, setPage] = useState(1);
  const load = useCallback(async (signal: AbortSignal) => {
    const principal = await refreshUser(signal);
    const [tickets, resources] = await Promise.all([loadAssignedTickets(client, page, signal), loadOwnWorkload(client, signal)]);
    return { tickets, resource: resources.items.find(row => row.user_id === principal.id) };
  }, [client, page, refreshUser]);
  const query = usePolling(load);
  const resource = query.data?.resource;
  return <>
    {resource && <Card className="technician-workload"><Space wrap size="large">
      <b>Tải của bạn: {resource.workload_minutes} phút</b><span>Khả dụng còn lại: {resource.residual_minutes} phút</span>
      <span>Đang giữ nguồn lực: {resource.active_count}/{resource.max_active}</span>
    </Space></Card>}
    {resource?.overloaded && <Alert type="warning" showIcon message="Vượt tải hiện tại (OVERLOAD)" description="Lượng việc thực tế đang vượt nguồn lực. Giữ công việc đang phụ trách; cần phối hợp với Supervisor." />}
    <Card className="ticket-list-card" title="Công việc được giao" extra={<Button type="text" icon={<Icon name="refresh" size={16} />} onClick={() => void query.refresh()}>Làm mới</Button>}>
      {query.error != null && <Alert type="error" showIcon message={errorText(query.error)} />}
      <Table<Ticket> rowKey="id" loading={query.loading} dataSource={query.error ? [] : query.data?.tickets.items || []}
        pagination={false} scroll={{ x: 820 }} locale={{ emptyText: <Empty description="Bạn chưa có công việc được giao ở trang này." /> }}
        columns={[
          { title: 'Yêu cầu', render: (_, ticket) => <Button type="link" className="ticket-link" disabled={query.loading || !!query.error || !user.permissions.includes('ticket.read_assigned')} onClick={() => open(ticket.id)}><TicketHeading code={ticket.code} title={ticket.title} /></Button> },
          { title: 'Trạng thái', render: (_, ticket) => <TicketStatus perspective="technician" ticketStatus={ticket.ticket_status} dispatchStatus={ticket.dispatch_status} /> },
          { title: 'Ưu tiên', render: (_, ticket) => <Tag color={ticket.priority === 'P1_CRITICAL' ? 'red' : undefined}>{priorityLabels[ticket.priority || ''] || 'Chưa xác định'}</Tag> },
          { title: 'Còn lại', render: (_, ticket) => `${ticket.remaining_minutes ?? 0} phút` },
          { title: 'Hạn xử lý', render: (_, ticket) => timestamp(ticket.due_at) },
        ]} />
      <Pagination current={page} pageSize={10} total={query.data?.tickets.total || 0} showSizeChanger={false} onChange={setPage} showTotal={total => `${total} công việc`} />
    </Card>
  </>;
}

export default function Workspace({ client, user }: { client: ApiClient; user: User }) {
  const [ticketId, setTicketId] = useState<number>();
  const [view, setView] = useState('assigned');
  return <Layout className="workspace-layout">
    <WorkspaceNav label="Kỹ thuật viên" selected={view} items={[{ key: 'assigned', label: 'Công việc được giao', icon: 'ticketNav' }, { key: 'search', label: 'Tra cứu cách sửa', icon: 'search' }]}
      onSelect={key => { setTicketId(undefined); setView(key); window.scrollTo({ top: 0 }); }} helpTitle="Xử lý theo hiện trạng">
      Nhận việc và bắt đầu là hai bước riêng. Cập nhật phần việc còn lại theo thực tế.
    </WorkspaceNav>
    <Layout.Content className="app-content"><div className="page-heading"><div><span className="eyebrow">KHÔNG GIAN KỸ THUẬT VIÊN</span>
      <Typography.Title level={2}>{view === 'search' ? 'Tra cứu cách sửa' : ticketId ? 'Chi tiết công việc' : 'Công việc đang phụ trách'}</Typography.Title>
      <p className="muted">{timezoneLabel} <span className="heading-separator">/</span> Tự cập nhật mỗi 5 giây khi màn hình đang mở</p>
    </div></div>
      {view === 'search' ? <ResolvedTicketSearch client={client} teamHistory /> : ticketId ? <TicketDetail key={ticketId} client={client} id={ticketId} back={() => setTicketId(undefined)} /> : <AssignedList client={client} user={user} open={setTicketId} />}
    <footer className="workspace-footer">IT Helpdesk <span>Chỉ xử lý công việc đang phụ trách</span></footer>
    </Layout.Content>
  </Layout>;
}
