import ActionPanel from '../../shared/ui/ActionPanel';
import { useEffect, useState } from 'react';
import { Alert, Button, Card, Form, Input } from 'antd';
import { ApiClient, useAction } from '../../shared/api/client';
import { ActionFeedback } from './TicketForm';
import { timestamp, type Ticket } from './contracts';

export default function ReopenForm({ client, ticket, blocked, refresh }: {
  client: ApiClient; ticket: Ticket; blocked: boolean; refresh: () => Promise<unknown>;
}) {
  const [form] = Form.useForm();
  const [version, setVersion] = useState<number>();
  const action = useAction(client, `ticket:${ticket.id}:reopen`, refresh);
  const request = ticket.requester_progress?.reopen_request;
  useEffect(() => {
    if (action.pending) form.setFieldsValue(JSON.parse(action.pending.body));
  }, [action.pending?.key, form]);
  const send = async (reason: string) => {
    const result = await action.execute(`/api/v1/tickets/${ticket.id}/reopen`, {
      expected_version: version ?? ticket.row_version, reason: reason.trim(),
    });
    if (result) { form.resetFields(); setVersion(undefined); await refresh(); }
  };
  if (ticket.ticket_status !== 'RESOLVED' && !action.pending) return null;
  return <Card title="Yêu cầu xử lý lại">
    <ActionFeedback action={action} />
    {ticket.requester_progress?.pending_reopen && <Alert type="warning" showIcon message="Chờ xử lý lại"
      description={request ? <><p className="preserve-text">{request.reason}</p><p>Đã yêu cầu: {timestamp(request.requested_at)} · #{request.review_case_id}</p></> : 'IT đang xác minh yêu cầu trước khi tiếp tục xử lý.'} />}
    {!ticket.requester_progress?.pending_reopen && <ActionPanel label="Yêu cầu xử lý lại" forceOpen={!!action.pending}><Form form={form} name={`reopen-${ticket.id}`} layout="vertical"
      disabled={blocked || action.busy || !!action.pending}
      onValuesChange={() => setVersion(value => value ?? ticket.row_version)} onFinish={values => void send(values.reason)}>
      <p>Nếu kết quả chưa đáp ứng, hãy mô tả vấn đề còn lại. IT sẽ xác nhận phần việc và nguồn lực trước khi tiếp tục.</p>
      <Form.Item name="reason" label="Lý do yêu cầu xử lý lại" rules={[{ required: true, whitespace: true, max: 2000 }]}>
        <Input.TextArea rows={3} maxLength={2000} />
      </Form.Item>
      {!action.pending && <Button type="primary" htmlType="submit" loading={action.busy}>Gửi yêu cầu xử lý lại</Button>}
    </Form></ActionPanel>}
    {action.pending && !action.pending.conflict && <Button disabled={blocked} loading={action.busy}
      onClick={() => void send('')}>Thử lại yêu cầu xử lý lại</Button>}
  </Card>;
}
