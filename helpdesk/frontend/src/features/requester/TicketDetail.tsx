import TicketSearchDrawer from '../../shared/ui/TicketSearchDrawer';
import ActionPanel from '../../shared/ui/ActionPanel';
import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Card, Descriptions, Empty, Form, Input, List, Pagination, Popconfirm, Space, Spin, Tabs, Tag, Typography } from 'antd';
import { loadComments, loadTicket } from '../../api';
import { ApiClient, errorText, useAction, usePolling } from '../../shared/api/client';
import TicketForm, { ActionFeedback } from './TicketForm';
import { dispatchLabels, jobLabels, priorityLabels, ticketLabels, timestamp } from './contracts';
import TicketStatus from '../../shared/ui/TicketStatus';
import ReopenForm from './ReopenForm';

export default function TicketDetail({ client, id, back }: { client: ApiClient; id: number; back: () => void }) {
  const [page, setPage] = useState(1);
  const [tab, setTab] = useState('comments');
  const [message, setMessage] = useState('');
  const [commentForm] = Form.useForm();
  const load = useCallback(async (signal: AbortSignal) => {
    const [ticket, comments] = await Promise.all([loadTicket(client, id, signal), loadComments(client, id, page, signal)]);
    return { ticket, comments };
  }, [client, id, page]);
  const query = usePolling(load);
  const comment = useAction(client, `ticket:${id}:comment`, query.refresh);
  const close = useAction(client, `ticket:${id}:close`, query.refresh);
  useEffect(() => {
    if (comment.pending) commentForm.setFieldsValue({ body: JSON.parse(comment.pending.body).body });
  }, [comment.pending?.key, commentForm]);
  const ticket = query.data?.ticket;
  const sendComment = async (values: { body: string }) => {
    const response = await comment.execute(`/api/v1/tickets/${id}/comments`, { body: values.body, visibility: 'PUBLIC_TO_REQUESTER' });
    if (response) { commentForm.setFieldsValue({ body: '' }); setMessage('Đã gửi trao đổi công khai.'); await query.refresh(); }
  };
  const confirmClose = async () => {
    const response = await close.execute(`/api/v1/tickets/${id}/confirm-close`, { expected_version: ticket!.row_version });
    if (response) { setMessage('Bạn đã xác nhận đóng yêu cầu.'); await query.refresh(); }
  };
  const blocked = query.loading || query.error != null;
  const pendingReopen = ticket?.requester_progress?.pending_reopen;
  return <><Space className="detail-toolbar" wrap><Button onClick={back}>← Yêu cầu của tôi</Button><Button onClick={() => void query.refresh()}>Làm mới</Button><TicketSearchDrawer client={client} /></Space>
    {query.error != null && <Alert type="error" showIcon message={errorText(query.error)} description="Nội dung hiển thị có thể đã cũ. Các thao tác tạm dừng đến khi tải lại thành công." />}
    {query.loading && !ticket && <div className="loading-panel" role="status"><Spin /> Đang tải yêu cầu…</div>}
    {message && <Alert type="success" showIcon message={message} closable onClose={() => setMessage('')} />}
    {ticket && <>
      <Card className="ticket-summary"><div className="ticket-summary-heading"><div><span className="ticket-code">{ticket.code}</span><Typography.Title level={3}>{ticket.title}</Typography.Title></div>
        <TicketStatus ticketStatus={ticket.ticket_status} dispatchStatus={ticket.dispatch_status} pendingReopen={pendingReopen} /></div>
        <p className="preserve-text">{ticket.description}</p>
        <Descriptions size="small" column={{ xs: 1, sm: 2, lg: 3 }} items={[
          { key: 'priority', label: 'Ưu tiên', children: <Tag color={ticket.priority === 'P1_CRITICAL' ? 'red' : undefined}>{priorityLabels[ticket.priority || ''] || 'Chưa xác định'}</Tag> },
          { key: 'due', label: 'Hạn xử lý', children: timestamp(ticket.due_at) },
          { key: 'remaining', label: 'Công việc còn lại', children: ticket.remaining_minutes == null ? 'Chưa xác định' : `${ticket.remaining_minutes} phút` },
          { key: 'estimate', label: 'Ước lượng', children: ticket.estimated_minutes == null ? 'Chưa xác định' : `${ticket.estimated_minutes} phút` },
          { key: 'created', label: 'Tiếp nhận', children: timestamp(ticket.created_at) },
          { key: 'updated', label: 'Cập nhật', children: timestamp(ticket.updated_at) },
          { key: 'version', label: 'Phiên bản / đầu vào', children: `${ticket.row_version} / ${ticket.input_revision}` },
        ]} />
      </Card>
      <div className="detail-grid"><div className="detail-main">
        {ticket.solution && <Card title="Kết quả xử lý"><p className="preserve-text">{ticket.solution}</p><p className="muted">Hoàn tất xử lý: {timestamp(ticket.resolved_at)}</p>
          <ActionFeedback action={close} />
          {pendingReopen && <Alert type="warning" showIcon message="Chờ xử lý lại. Bạn chưa thể xác nhận đóng yêu cầu." />}
          {ticket.ticket_status === 'CLOSED' ? <Tag color="green">Đã đóng · {timestamp(ticket.closed_at)}</Tag> :
            close.pending && !close.pending.conflict ? <Button type="primary" disabled={blocked || !!pendingReopen} loading={close.busy} onClick={() => void confirmClose()}>Thử lại xác nhận đóng</Button> :
              <Popconfirm title="Xác nhận kết quả đã đáp ứng yêu cầu?" description="Yêu cầu sẽ được đóng sau khi bạn xác nhận." okText="Xác nhận đóng" cancelText="Xem lại" onConfirm={confirmClose}
                disabled={blocked || !ticket.requester_progress?.can_confirm_close || close.busy || !!close.pending}>
                <Button type="primary" disabled={blocked || !ticket.requester_progress?.can_confirm_close || close.busy || !!close.pending}>Xác nhận đóng yêu cầu</Button>
              </Popconfirm>}
        </Card>}
        <ReopenForm client={client} ticket={ticket} blocked={blocked} refresh={query.refresh} />
        <Card><Tabs activeKey={tab} onChange={setTab} items={[
          { key: 'comments', label: 'Trao đổi công khai', children: <>
            <p className="muted">Nội dung tại đây được chia sẻ với IT. Phản hồi không tự chuyển trạng thái xử lý.</p>
            <List dataSource={query.data?.comments.items || []} loading={query.loading} locale={{ emptyText: <Empty description="Chưa có trao đổi công khai." /> }} renderItem={item =>
              <List.Item><div className="comment-item"><p className="preserve-text">{item.body}</p><small className="muted">{timestamp(item.created_at)}</small></div></List.Item>} />
            <Pagination current={page} pageSize={10} total={query.data?.comments.total || 0} onChange={setPage} showSizeChanger={false} />
            <div className="comment-compose"><ActionFeedback action={comment} />
              <ActionPanel label="Viết trao đổi" forceOpen={!!comment.pending}><Form form={commentForm} layout="vertical" onFinish={sendComment} disabled={blocked || comment.busy || !!comment.pending}>
                <Form.Item name="body" label="Nội dung trao đổi"
                  rules={[{ required: true, whitespace: true, max: 20000, message: 'Nhập nội dung trao đổi.' }]}>
                  <Input.TextArea rows={3} maxLength={20000} placeholder="Bổ sung tình trạng, trả lời câu hỏi của IT…" />
                </Form.Item>
                {!comment.pending && <Button type="primary" htmlType="submit" loading={comment.busy}>Gửi trao đổi</Button>}
              </Form></ActionPanel>
              {comment.pending && !comment.pending.conflict && <Button type="primary" loading={comment.busy} onClick={() => void sendComment({ body: '' })}>Thử lại trao đổi trước</Button>}
            </div>
          </> },
          { key: 'supplement', label: 'Bổ sung thông tin', children: <TicketForm client={client} ticket={ticket} disabled={blocked || ticket.ticket_status === 'CLOSED'} refetch={query.refresh}
            onSaved={() => { setMessage('Đã tiếp nhận thông tin bổ sung.'); setTab('comments'); }} /> },
        ]} /></Card>
      </div><aside className="detail-aside"><Card title="Tiến trình yêu cầu">
        <div className="progress-line"><span className="progress-dot" /><div><b>Tiếp nhận</b><p>{timestamp(ticket.created_at)}</p></div></div>
        <div className="progress-line"><span className="progress-dot" /><div><b>Phân tích đầu vào {ticket.input_revision}</b><p>{ticket.requester_progress?.analysis_job ? jobLabels[ticket.requester_progress.analysis_job.status] : 'Chưa có tiến trình cho đầu vào hiện tại'}</p></div></div>
        <div className="progress-line"><span className="progress-dot" /><div><b>{dispatchLabels[ticket.dispatch_status]}</b><p>Cập nhật: {timestamp(ticket.updated_at)}</p></div></div>
        {ticket.assignment ? <div className="progress-line"><span className="progress-dot" /><div><b>Đã giao xử lý</b><p>{timestamp(ticket.assignment.assigned_at)}</p><p>{ticket.assignment.accepted_at ? `IT đã nhận · ${timestamp(ticket.assignment.accepted_at)}` : 'Chờ IT nhận việc'}</p></div></div> : <p className="muted">{ticket.ticket_status === 'CLOSED' ? 'Phân công đã kết thúc khi yêu cầu được đóng.' : 'Chưa có người phụ trách được ghi nhận.'}</p>}
        {ticket.requester_progress?.reviews.map(review => <Alert key={review.id} type={review.kind === 'PENDING_REOPEN' ? 'warning' : 'info'} showIcon message={review.message}
          description={`Cập nhật: ${timestamp(review.requested_at || review.created_at)}`} />)}
        {ticket.dispatch_status === 'QUEUED' && <p className="muted">Hệ thống kiểm tra lại nguồn lực định kỳ. Bạn có thể tiếp tục trao đổi với IT.</p>}
      </Card><div className="sla-note"><b>Về hạn xử lý</b><p>Hạn vẫn được tính khi chờ bổ sung. Thời lượng là ước lượng theo phút, chưa phải cam kết thời điểm hoàn thành.</p></div></aside></div>
    </>}
  </>;
}

