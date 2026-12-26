import TicketSearchDrawer from '../../shared/ui/TicketSearchDrawer';
import ActionPanel from '../../shared/ui/ActionPanel';
import SimilarResolvedTickets from './SimilarResolvedTickets';
import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Card, Descriptions, Form, Input, InputNumber, Space, Spin, Tag, Typography } from 'antd';
import { loadOwnWorkload, loadTicket } from '../../api';
import { useSession } from '../auth/session';
import { ApiClient, errorText, usePolling } from '../../shared/api/client';
import { priorityLabels, technicianLabels, timestamp, useTechnicianCommand } from './contracts';
import TicketStatus from '../../shared/ui/TicketStatus';
import UnableForm from './UnableForm';

export default function TicketDetail({ client, id, back }: { client: ApiClient; id: number; back: () => void }) {
  const { refreshUser, authorityError } = useSession();
  const [progressForm] = Form.useForm();
  const [resolveForm] = Form.useForm();
  const [message, setMessage] = useState('');
  const [responseWarnings, setResponseWarnings] = useState<string[]>([]);
  const load = useCallback(async (signal: AbortSignal) => {
    const user = await refreshUser(signal);
    const [ticket, resources] = await Promise.all([loadTicket(client, id, signal), loadOwnWorkload(client, signal)]);
    // A successful GET may come from Own or Dept. Processing requires a
    // current Assigned identity as well as the current Technician permission.
    const resource = resources.items.find(row => row.user_id === user.id);
    const owner = user.permissions.includes('ticket.read_assigned') && resource !== undefined
      && ticket.assignment?.technician_id === resource.technician_id;
    return { ticket, resource, owner };
  }, [client, id, refreshUser]);
  const query = usePolling(load);
  const ticket = query.data?.ticket;
  const command = useTechnicianCommand(client, id, ticket?.assignment?.id, query.refresh);
  useEffect(() => {
    if (command.pending?.path.endsWith('/progress')) progressForm.setFieldsValue(JSON.parse(command.pending.body));
    else if (!progressForm.isFieldTouched('remaining_minutes')) progressForm.setFields([
      { name: 'remaining_minutes', value: ticket?.remaining_minutes, touched: false },
    ]);
    if (command.pending?.path.endsWith('/resolve')) resolveForm.setFieldsValue(JSON.parse(command.pending.body));
  }, [command.pending?.key, ticket?.row_version, progressForm, resolveForm]);
  const checked = !query.loading && query.error == null && authorityError == null;
  const isOwner = query.data?.owner === true;
  const accepted = !!ticket?.assignment?.accepted_at;
  const ready = checked && isOwner && !command.busy && !command.pending;
  const canProgress = accepted && ['IN_PROGRESS', 'WAITING_REQUESTER'].includes(ticket?.ticket_status || '');
  const perform = async (name: string, values: Record<string, unknown> = {}) => {
    if (!checked || !isOwner || !ticket) return false;
    const result = await command.execute(name, { expected_version: ticket.row_version, ...values });
    if (result) {
      setResponseWarnings(result.warnings);
      const messages: Record<string, string> = { accept: 'Đã nhận việc. Bạn có thể bắt đầu xử lý.', start: 'Đã bắt đầu xử lý.',
        progress: 'Đã cập nhật phần việc còn lại.', unable: 'Đã gửi báo không thể xử lý. Bạn tiếp tục là người phụ trách trong khi chờ Supervisor quyết định.', resolve: 'Đã ghi solution và giải phóng tải. Giữ assignment đến khi requester xác nhận đóng.' };
      setMessage(messages[name] || 'Đã cập nhật.');
      if (name === 'progress') progressForm.resetFields();
      if (name === 'resolve') resolveForm.resetFields();
      const refreshed = await query.refresh();
      if (refreshed) setResponseWarnings(refreshed.resource?.warnings || []);
      return true;
    }
    return false;
  };
  const overload = query.data?.resource?.overloaded || responseWarnings.includes('OVERLOAD');
  return <>
    <Space className="detail-toolbar" wrap><Button onClick={back}>← Công việc được giao</Button><Button onClick={() => void query.refresh()}>Làm mới</Button><TicketSearchDrawer client={client} teamHistory /></Space>
    {(query.error != null || authorityError != null) && <Alert type="error" showIcon message={errorText(query.error || authorityError)} description="Đang chặn thao tác cũ. Tải lại hiện trạng và quyền trước khi tiếp tục." />}
    {query.loading && !ticket && <div className="loading-panel" role="status"><Spin /> Đang tải công việc…</div>}
    {ticket && <>
      {!isOwner && <Alert type="warning" showIcon message="Bạn không còn là technician đang phụ trách yêu cầu này." description="Quyền xem Own không cho phép tiếp tục xử lý trong Technician workspace. Về danh sách để xem công việc hiện tại." />}
      {message && <Alert type="success" showIcon message={message} closable onClose={() => setMessage('')} />}
      {overload && <Alert type="warning" showIcon message="Vượt tải hiện tại (OVERLOAD)" description="Đã ghi nhận lượng việc thực tế vượt nguồn lực. Cần phối hợp với Supervisor để xử lý vượt tải." />}
      <Card className="ticket-summary"><div className="ticket-summary-heading"><div><span className="ticket-code">{ticket.code}</span><Typography.Title level={3}>{ticket.title}</Typography.Title></div>
        <TicketStatus perspective="technician" ticketStatus={ticket.ticket_status} dispatchStatus={ticket.dispatch_status} /></div>
        <p className="preserve-text">{ticket.description}</p>
        <Descriptions size="small" column={{ xs: 1, sm: 2, lg: 3 }} items={[
          { key: 'priority', label: 'Ưu tiên', children: <Tag color={ticket.priority === 'P1_CRITICAL' ? 'red' : undefined}>{priorityLabels[ticket.priority || ''] || 'Chưa xác định'}</Tag> },
          { key: 'due', label: 'Hạn xử lý', children: timestamp(ticket.due_at) },
          { key: 'remaining', label: 'Công việc còn lại', children: `${ticket.remaining_minutes ?? 0} phút` },
          { key: 'accepted', label: 'Nhận việc', children: ticket.assignment?.accepted_at ? timestamp(ticket.assignment.accepted_at) : 'Chưa nhận' },
          { key: 'updated', label: 'Cập nhật', children: timestamp(ticket.updated_at) },
          { key: 'version', label: 'Phiên bản hiện tại', children: ticket.row_version },
        ]} />
        {ticket.due_at && !['RESOLVED', 'CLOSED'].includes(ticket.ticket_status) && new Date(ticket.due_at).getTime() < Date.now()
          && <Tag color="red">Đã quá hạn xử lý</Tag>}
      </Card>
      <Card title="Xử lý công việc" className="technician-actions">
        {command.error != null && <Alert type="error" showIcon message={errorText(command.error)} />}
        {command.pending?.conflict && <Alert type="warning" showIcon message="Hiện trạng hoặc quyền đã thay đổi. Thao tác cũ bị chặn."
          action={<Space wrap><Button onClick={() => void command.review()} disabled={command.busy}>Tải lại hiện trạng</Button>
            <Button onClick={command.acknowledge} disabled={!command.reviewReady || !checked}>Tôi đã xem lại</Button></Space>} />}
        {command.pending && !command.pending.conflict && <Alert type="info" showIcon message="Đang giữ nguyên nội dung lần gửi trước."
          description="Nếu mất phản hồi, tải lại hiện trạng rồi thử lại lần gửi cũ. Có thể trở về màn hình này sau khi điều hướng."
          action={<Button type="primary" loading={command.busy} disabled={!checked || !isOwner || command.busy}
            onClick={() => void perform(command.pending!.path.split('/').pop()!, JSON.parse(command.pending!.body))}>Thử lại thao tác trước</Button>} />}
        <Space wrap className="technician-lifecycle">
          <Button type="primary" disabled={!ready || ticket.ticket_status !== 'ASSIGNED' || accepted} onClick={() => void perform('accept')}>Nhận việc</Button>
          <Button type="primary" disabled={!ready || ticket.ticket_status !== 'ASSIGNED' || !accepted} onClick={() => void perform('start')}>Bắt đầu xử lý</Button>
        </Space>
        <p className="muted">Nhận việc lưu thời điểm nhận; chỉ “Bắt đầu xử lý” mới chuyển sang đang xử lý.</p>
        {ticket.ticket_status === 'WAITING_REQUESTER' && <Alert type="info" showIcon message="Đang chờ requester bổ sung. Cập nhật remaining không tự tiếp tục xử lý."
          description="Giữ reservation và hạn xử lý. Việc tiếp tục cần xác nhận đủ thông tin qua thao tác riêng theo quy trình." />}
        <div className="technician-form-grid">
          <section><Typography.Title level={4}>Phần việc còn lại</Typography.Title>
            <ActionPanel label="Cập nhật phần việc còn lại" forceOpen={!!command.pending?.path.endsWith('/progress')}><Form form={progressForm} layout="vertical" onFinish={values => void perform('progress', {
              remaining_minutes: values.remaining_minutes, ...(values.note?.trim() ? { note: values.note.trim() } : {}),
            })} disabled={!ready || !canProgress}>
              <Form.Item name="remaining_minutes" label="Remaining (phút)" rules={[{ required: true, message: 'Nhập số phút còn lại.' },
                { type: 'integer', min: 0, max: Number.MAX_SAFE_INTEGER, message: 'Nhập số phút nguyên, không âm.' }]}>
                <InputNumber min={0} max={Number.MAX_SAFE_INTEGER} precision={0} addonAfter="phút" style={{ width: '100%' }} />
              </Form.Item>
              <Form.Item name="note" label="Ghi chú thực tế" rules={[{ max: 20000, message: 'Tối đa 20.000 ký tự.' }]}><Input.TextArea rows={3} maxLength={20000} /></Form.Item>
              <p className="muted">Cho phép báo tăng theo thực tế. Bạn sẽ nhận cảnh báo nếu vượt tải.</p>
              <Button htmlType="submit" type="primary" disabled={!ready || !canProgress}>Cập nhật remaining</Button>
            </Form></ActionPanel>
          </section>
          <section><Typography.Title level={4}>Giải pháp và kết quả</Typography.Title>
            <ActionPanel label="Ghi giải pháp và kết quả" forceOpen={!!command.pending?.path.endsWith('/resolve')}><Form form={resolveForm} layout="vertical" onFinish={values => void perform('resolve', { solution: values.solution.trim() })}
              disabled={!ready || ticket.ticket_status !== 'IN_PROGRESS' || !accepted}>
              <Form.Item name="solution" label="Solution bắt buộc" rules={[{ required: true, whitespace: true, max: 20000, message: 'Nhập giải pháp và kết quả đã kiểm tra.' }]}>
                <Input.TextArea rows={5} maxLength={20000} placeholder="Đã xử lý gì và kiểm tra kết quả như thế nào?" />
              </Form.Item>
              <p className="muted">Resolve đưa remaining về 0 và giải phóng tải; assignment giữ đến close.</p>
              <Button htmlType="submit" type="primary" disabled={!ready || ticket.ticket_status !== 'IN_PROGRESS' || !accepted}>Ghi solution và resolve</Button>
            </Form></ActionPanel>
          </section>
        </div>
      </Card>
      {['ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER'].includes(ticket.ticket_status) && <UnableForm key={`unable-${id}`} version={ticket.row_version} enabled={ready}
        submit={payload => perform('unable', payload)} />}
      {query.error == null && authorityError == null && <SimilarResolvedTickets client={client} id={id} revision={ticket.input_revision} />}
      {ticket.solution && <Card title="Kết quả đã ghi" className="technician-solution"><p className="preserve-text">{ticket.solution}</p><p className="muted">Resolve: {timestamp(ticket.resolved_at)}</p></Card>}
    </>}
  </>;
}
