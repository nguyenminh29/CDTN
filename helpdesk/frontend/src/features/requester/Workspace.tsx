import ResolvedTicketSearch from '../../shared/ui/ResolvedTicketSearch';
import { useCallback, useState } from 'react';
import { Alert, Button, Card, Empty, Layout, List, Pagination, Space, Table, Tag, Typography } from 'antd';
import { loadNotifications, loadTickets } from '../../api';
import { ApiClient, errorText, useAction, usePolling } from '../../shared/api/client';
import TicketForm, { ActionFeedback } from './TicketForm';
import TicketDetail from './TicketDetail';
import { dispatchLabels, priorityLabels, ticketLabels, timestamp, timezoneLabel, type Ticket, type User } from './contracts';
import TicketStatus from '../../shared/ui/TicketStatus';
import WorkspaceNav from '../../shared/ui/WorkspaceNav';
import Icon from '../../shared/ui/Icon';
import TicketHeading from '../../shared/ui/TicketHeading';

function TicketList({ client, open }: { client: ApiClient; open: (id: number) => void }) {
  const [page, setPage] = useState(1);
  const load = useCallback((signal: AbortSignal) => loadTickets(client, page, signal), [client, page]);
  const query = usePolling(load);
  return <Card className="ticket-list-card requester-ticket-list" title="Danh sách yêu cầu" extra={<Button type="text" icon={<Icon name="refresh" size={16} />} onClick={() => void query.refresh()}>Làm mới</Button>}>
    {query.error != null && <Alert type="error" showIcon message={errorText(query.error)} />}
    <Table<Ticket> rowKey="id" loading={query.loading} dataSource={query.data?.items || []} pagination={false}
      locale={{ emptyText: <Empty description="Bạn chưa có yêu cầu nào ở trang này." /> }} scroll={{ x: 760 }}
      columns={[
        { title: 'Yêu cầu', dataIndex: 'title', render: (_, ticket) => <Button type="link" className="ticket-link" onClick={() => open(ticket.id)}><TicketHeading code={ticket.code} title={ticket.title} /></Button> },
        { title: 'Tiến độ', render: (_, ticket) => <TicketStatus ticketStatus={ticket.ticket_status} dispatchStatus={ticket.dispatch_status} pendingReopen={ticket.requester_progress?.pending_reopen} /> },
        { title: 'Ưu tiên', render: (_, ticket) => <Tag color={ticket.priority === 'P1_CRITICAL' ? 'red' : 'default'}>{priorityLabels[ticket.priority || ''] || 'Chưa xác định'}</Tag> },
        { title: 'Hạn xử lý', render: (_, ticket) => timestamp(ticket.due_at) },
      ]} />
    <Pagination current={page} pageSize={10} total={query.data?.total || 0} onChange={setPage} showSizeChanger={false} showTotal={total => `${total} yêu cầu`} />
  </Card>;
}

function Notifications({ client, open }: { client: ApiClient; open: (id: number) => void }) {
  const [page, setPage] = useState(1);
  const load = useCallback((signal: AbortSignal) => loadNotifications(client, page, signal), [client, page]);
  const query = usePolling(load);
  const action = useAction(client, 'notifications:read', query.refresh);
  const mark = async (id: number) => {
    const response = await action.execute('/api/v1/notifications', { notification_ids: [id] }, 'PATCH');
    if (response) await query.refresh();
  };
  return <Card title="Thông báo của tôi" extra={<Button onClick={() => void query.refresh()}>Làm mới</Button>}>
    <ActionFeedback action={action} />
    {query.error != null && <Alert type="error" showIcon message={errorText(query.error)} />}
    {action.pending && !action.pending.conflict && <Button loading={action.busy} onClick={() => void mark(0)}>Thử lại đánh dấu đã đọc</Button>}
    <List loading={query.loading} dataSource={query.data?.items || []} locale={{ emptyText: <Empty description="Chưa có thông báo." /> }} renderItem={item =>
      <List.Item className={!item.read_at ? 'unread-notification' : ''} actions={[
        ...(item.ticket_id ? [<Button key="view" onClick={() => open(item.ticket_id!)}>Xem yêu cầu</Button>] : []),
        ...(!item.read_at ? [<Button key="read" disabled={action.busy || !!action.pending || !!query.error} onClick={() => void mark(item.id)}>Đánh dấu đã đọc</Button>] : []),
      ]}><List.Item.Meta title={<Space>{!item.read_at && <span className="unread-dot" />}{item.message}</Space>} description={timestamp(item.created_at)} /></List.Item>} />
    <Pagination current={page} pageSize={10} total={query.data?.total || 0} onChange={setPage} showSizeChanger={false} />
  </Card>;
}

export default function Workspace({ client, user }: { client: ApiClient; user: User }) {
  const [view, setView] = useState<'list' | 'create' | 'detail' | 'notifications' | 'search'>('list');
  const [ticketId, setTicketId] = useState(0);
  const open = (id: number) => { setTicketId(id); setView('detail'); };
  const [createReview, setCreateReview] = useState<Ticket[]>([]);
  const refetchCreate = async () => {
    try { const result = await loadTickets(client, 1, new AbortController().signal); setCreateReview(result.items); return result; }
    catch { return undefined; }
  };
  return <Layout className="workspace-layout">
    <WorkspaceNav label="Không gian của bạn" selected={view === 'search' ? 'search' : view === 'notifications' ? 'notifications' : 'list'}
      items={[{ key: 'list', label: 'Yêu cầu của tôi', icon: 'ticketNav' }, { key: 'notifications', label: 'Thông báo', icon: 'bell' }, { key: 'search', label: 'Tra cứu cách sửa', icon: 'search' }]}
      onSelect={key => { setView(key as 'list' | 'notifications' | 'search'); window.scrollTo({ top: 0 }); }} helpTitle="Mô tả rõ, hỗ trợ nhanh">
      Cho IT biết lỗi xảy ra ở đâu và bạn đã thử những cách nào.
    </WorkspaceNav>
    <Layout.Content className="app-content"><div className="page-heading"><div><span className="eyebrow">KHÔNG GIAN CỦA BẠN</span>
      <Typography.Title level={2}>{view === 'search' ? 'Tra cứu cách sửa' : view === 'create' ? 'Tạo yêu cầu hỗ trợ' : view === 'detail' ? 'Chi tiết yêu cầu' : view === 'notifications' ? 'Thông báo' : 'Yêu cầu của tôi'}</Typography.Title>
      <p className="muted">{timezoneLabel} <span className="heading-separator">/</span> Tự cập nhật mỗi 5 giây khi màn hình đang mở</p></div>
      {user.permissions.includes('ticket.create') && <Button type="primary" size="large" icon={<Icon name="plus" size={18} />} onClick={() => setView('create')}>Tạo yêu cầu</Button>}
    </div>
      {view === 'list' && <><div className="service-note"><span className="service-note-icon"><Icon name="message" size={18} /></span><div><b>Mọi trao đổi được lưu cùng yêu cầu của bạn</b><p>Mở một yêu cầu để xem chi tiết hoặc bổ sung thông tin cho IT.</p></div></div><TicketList client={client} open={open} /></>}
      {view === 'notifications' && <Notifications client={client} open={open} />}
      {view === 'detail' && <TicketDetail key={ticketId} client={client} id={ticketId} back={() => setView('list')} />}
      {view === 'create' && <Card className="ticket-form-card" title="Thông tin yêu cầu" extra={<Button onClick={() => setView('list')}>Về danh sách</Button>}>
        <p className="muted">Yêu cầu được tiếp nhận ngay. Bạn có thể theo dõi phân tích và phân công sau khi gửi.</p>
        <TicketForm client={client} refetch={refetchCreate} onSaved={open} />
        {!!createReview.length && <div className="conflict-review"><Typography.Title level={5}>Các yêu cầu vừa tải lại</Typography.Title>{createReview.map(ticket => <p key={ticket.id}><Button type="link" onClick={() => open(ticket.id)}>{ticket.title}</Button> · {ticketLabels[ticket.ticket_status]}</p>)}</div>}
      </Card>}
      {view === 'search' && <ResolvedTicketSearch client={client} />}
    <footer className="workspace-footer">IT Helpdesk <span>Trao đổi công khai với đội ngũ IT · Dữ liệu theo quyền tài khoản</span></footer>
    </Layout.Content>
  </Layout>;
}
