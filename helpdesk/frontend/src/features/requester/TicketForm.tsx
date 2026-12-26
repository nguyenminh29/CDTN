import { deviceServiceOptions } from '../../shared/config/deviceServices';
import { Alert, Button, Divider, Form, Input, Select, Space, Typography } from 'antd';
import { useEffect, useState } from 'react';
import { ApiClient, errorText, useAction } from '../../shared/api/client';
import type { Ticket } from './contracts';
import { levelLabels, scopeOptions, ticketInput, workOptions, type TicketFormValues } from './priorityQuestions';

export function ActionFeedback({ action }: { action: ReturnType<typeof useAction> }) {
  return <div aria-live="polite">
    {action.error != null && <Alert showIcon type="error" message={errorText(action.error)} />}
    {action.pending && !action.pending.conflict && !action.busy && <Alert type="warning" showIcon
      message="Kết quả lần gửi trước chưa được xác định. Thử lại sẽ gửi đúng nội dung đã lưu trong phiên này." />}
    {action.pending?.conflict && <Alert type="warning" showIcon message="Hãy xem lại hiện trạng vừa tải trước khi tiếp tục."
      action={<Space wrap><Button onClick={() => void action.review()}>Tải lại hiện trạng</Button>
        <Button disabled={!action.reviewReady} onClick={action.acknowledge}>Tôi đã xem lại</Button></Space>} />}
  </div>;
}

export default function TicketForm({ client, ticket, refetch, onSaved, disabled = false }: {
  client: ApiClient; ticket?: Ticket; refetch: () => Promise<unknown>;
  onSaved: (id: number) => void; disabled?: boolean;
}) {
  const [form] = Form.useForm();
  const [mode, setMode] = useState<'AUTO' | 'INPUT'>('AUTO');
  const intakeRequired = !ticket || ticket.ticket_status === 'OPEN';
  const action = useAction(client, ticket ? `ticket:${ticket.id}:supplement` : 'create', refetch);
  const scope = Form.useWatch('affectedScope', form);
  const stored = action.pending ? JSON.parse(action.pending.body) as Ticket : ticket;
  const storedLabel = action.pending ? 'Giữ mức đã gửi' : 'Giữ mức đã lưu';
  useEffect(() => {
    if (!action.pending) form.setFieldsValue(ticket ? { ...ticket, intake_answers: ticket.intake_status?.answers ?? undefined,
      workStatus: 'KEEP', affectedScope: 'KEEP', reason: '' } : { workStatus: undefined, affectedScope: undefined });
    else form.setFieldsValue({ ...JSON.parse(action.pending.body), workStatus: 'KEEP', affectedScope: 'KEEP' });
  }, [ticket?.id, action.pending?.key, form]);
  const submit = async (values: TicketFormValues) => {
    const input = ticketInput(values, ticket);
    const payload = ticket ? { ...input, reason: values.reason, expected_version: ticket.row_version, mode } : input;
    const response = await action.execute<{ id: number }>(ticket ? `/api/v1/tickets/${ticket.id}/supplements` : '/api/v1/tickets', payload);
    if (response) { form.resetFields(); await refetch(); onSaved(response.id); }
  };
  const retry = async () => {
    const response = await action.execute<{ id: number }>('', {});
    if (response) { form.resetFields(); await refetch(); onSaved(response.id); }
  };
  return <><ActionFeedback action={action} />
    {ticket && <Alert type="info" showIcon message="Bổ sung theo hiện trạng"
      description="Tự động: trước giao cập nhật đầu vào và phân tích lại; sau giao lưu thành trao đổi công khai. Sửa đầu vào sau giao cần IT xem xét và vẫn giữ người phụ trách." />}
    <Form form={form} layout="vertical" onFinish={submit} requiredMark disabled={disabled || action.busy || !!action.pending}>
      <Typography.Title level={4}>Bạn đang gặp vấn đề gì?</Typography.Title>
      <Typography.Paragraph type="secondary">Bạn không cần biết nguyên nhân kỹ thuật. Hãy kể điều đang xảy ra theo cách của bạn.</Typography.Paragraph>
      <Form.Item name="title" label="Tiêu đề" rules={[{ required: true, whitespace: true, max: 255, message: 'Nhập tiêu đề (tối đa 255 ký tự).' }]}>
        <Input maxLength={255} placeholder="Ví dụ: Máy tính không kết nối được Wi-Fi" />
      </Form.Item>
      <Form.Item name="description" label="Mô tả vấn đề" rules={[{ required: true, whitespace: true, max: 20000, message: 'Nhập mô tả vấn đề.' }]}>
        <Input.TextArea rows={5} maxLength={20000} showCount placeholder="Thiết bị / dịch vụ nào gặp lỗi? Lỗi xuất hiện khi nào? Bạn đã thử những gì?" />
      </Form.Item>
      <Divider />
      <Typography.Title level={4}>Cho biết thêm một chút</Typography.Title>
      <Typography.Paragraph type="secondary">
        {intakeRequired ? 'Trả lời hai câu hỏi dưới đây để hệ thống có đủ thông tin tiếp nhận. ' : 'Bạn có thể làm rõ thiết bị và hiện tượng khi bổ sung thông tin. '}
        Nếu chưa xác định được, chọn “Tôi chưa rõ” và kể điều bạn quan sát được; IT sẽ xem xét giúp bạn.
      </Typography.Paragraph>
        <Form.Item name={['intake_answers', 'service']} label="1. Thiết bị hoặc dịch vụ nào cần được hỗ trợ?" rules={[{ required: intakeRequired, message: 'Chọn thiết bị/dịch vụ hoặc chọn “Tôi chưa rõ”.' }]}>
          <Select placeholder="Chọn điều bạn biết…" options={deviceServiceOptions} />
        </Form.Item>
        <Form.Item name={['intake_answers', 'symptom']} label="2. Cụ thể bạn làm gì và thấy hiện tượng nào?" rules={[{ required: intakeRequired, whitespace: true, max: 1600, message: 'Mô tả điều bạn làm và hiện tượng quan sát được.' }]}>
          <Input.TextArea rows={3} maxLength={1600} showCount placeholder="Ví dụ: Máy nhìn thấy tên Wi-Fi văn phòng nhưng không kết nối được." />
        </Form.Item>
      <Divider />
      <Typography.Paragraph type="secondary">Bạn chỉ cần báo điều mình quan sát được, không cần tự đánh giá mức ưu tiên. IT có thể xác minh và điều chỉnh khi cần.</Typography.Paragraph>
      <div className="form-grid">
        <Form.Item name="workStatus" label="Hiện bạn có tiếp tục làm công việc này được không?"
          rules={[{ required: true, message: 'Chọn hiện trạng công việc của bạn.' }]}>
          <Select placeholder="Chọn điều đúng với bạn…" options={[
            ...(stored ? [{ value: 'KEEP', label: `${storedLabel}: ${levelLabels[stored.urgency]}` }] : []), ...workOptions,
          ]} />
        </Form.Item>
        <Form.Item name="affectedScope" label="Bạn biết những ai cũng gặp tình trạng này?"
          rules={[{ required: true, message: 'Chọn phạm vi bạn biết hoặc “Tôi chưa rõ ai khác bị”.' }]}>
          <Select placeholder="Chỉ chọn điều bạn biết…" options={[
            ...(stored ? [{ value: 'KEEP', label: `${storedLabel}: ${levelLabels[stored.impact]}` }] : []), ...scopeOptions,
          ]} />
        </Form.Item>
      </div>
      {scope === 'UNKNOWN' && <Alert type="info" showIcon message="Chưa rõ ai khác bị: hệ thống tạm tính mức ảnh hưởng trung bình để tiếp nhận. IT có thể xác minh lại." />}
      {ticket && !action.pending && <Typography.Paragraph type="secondary">Bạn có thể giữ mức đã lưu nếu chưa có thông tin mới. Lựa chọn này không khẳng định ai khác đang gặp lỗi.</Typography.Paragraph>}
      {ticket && <><Form.Item label="Cách bổ sung"><Select value={mode} onChange={setMode} options={[
        { value: 'AUTO', label: 'Tự động theo hiện trạng' }, { value: 'INPUT', label: 'Cập nhật đầu vào và phân tích lại' },
      ]} /></Form.Item><Form.Item name="reason" label="Lý do bổ sung" rules={[{ required: true, whitespace: true, max: 2000, message: 'Nhập lý do bổ sung.' }]}><Input.TextArea rows={2} maxLength={2000} /></Form.Item></>}
      {!action.pending && <Button type="primary" htmlType="submit" size="large" loading={action.busy}>{ticket ? 'Gửi bổ sung' : 'Gửi yêu cầu'}</Button>}
    </Form>
    {action.pending && !action.pending.conflict && <Button type="primary" loading={action.busy} onClick={() => void retry()}>Thử lại lần gửi trước</Button>}
  </>;
}
