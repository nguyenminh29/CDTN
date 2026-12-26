import ActionPanel from '../../shared/ui/ActionPanel';
import { useState } from 'react';
import { Alert, Button, Card, Form, Input, InputNumber } from 'antd';
import type { CandidatePage, ResumeReopenDecision, SupervisorCommand } from './contracts';

export default function ResumeReopenForm({ snapshot, command, checked, refresh }: {
  snapshot: CandidatePage; command: SupervisorCommand; checked: boolean; refresh: () => Promise<unknown>;
}) {
  const [form] = Form.useForm();
  const [version, setVersion] = useState<number>();
  const [message, setMessage] = useState('');
  const validated = snapshot.ticket.information_source === 'MANUAL_VALIDATED'
    && snapshot.ticket.validated_revision === snapshot.ticket.input_revision;
  const blocked = snapshot.review_cases.some(r => r.blocker && !['REOPEN_REQUEST', 'CRITICAL', 'SLA_RISK', 'SLA_BREACHED'].includes(r.reason_code));
  const locked = !checked || command.busy || !!command.pending || !validated || blocked;
  return <Card title="Tiếp tục xử lý lại với người hiện tại" className="supervisor-panel">
    {message && <Alert type="success" showIcon message={message} />}
    {(!validated || blocked) && <Alert type="warning" showIcon message="Cần validation hiện hành và giải quyết blocker thông tin trước khi tiếp tục." />}
    <p>Supervisor xác nhận số phút còn lại và lý do tiếp tục với Technician #{snapshot.assignment?.technician_id}. Quyết định này ghi nhận ngoại lệ Critical / nguy cơ trễ hoặc quá hạn đang hiển thị. Hạn xử lý gốc được giữ.</p>
    <ActionPanel label="Mở tiếp tục xử lý lại" forceOpen={!!command.pending?.path.endsWith('/review-decision') && JSON.parse(command.pending.body).action === 'RESUME_REOPEN'}><Form name={`resume-reopen-${snapshot.ticket.id}`} form={form} layout="vertical" disabled={locked}
      onValuesChange={() => setVersion(value => value ?? snapshot.ticket.row_version)} onFinish={async values => {
        const payload: ResumeReopenDecision = { action: 'RESUME_REOPEN', expected_version: version ?? snapshot.ticket.row_version,
          remaining_minutes: values.remaining_minutes, reason: values.reason.trim() };
        const result = await command.execute('review-decision', payload);
        if (result) { setMessage('Đã đặt nguồn lực và tiếp tục xử lý lại.'); form.resetFields(); setVersion(undefined); await refresh(); }
      }}>
      <Form.Item name="remaining_minutes" label="Số phút xử lý lại được xác nhận" rules={[{ required: true }, { type: 'integer', min: 1, max: Number.MAX_SAFE_INTEGER }]}>
        <InputNumber min={1} precision={0} max={Number.MAX_SAFE_INTEGER} addonAfter="phút" style={{ width: '100%' }} />
      </Form.Item>
      <Form.Item name="reason" label="Lý do tiếp tục xử lý lại" rules={[{ required: true, whitespace: true, max: 2000 }]}>
        <Input.TextArea rows={3} maxLength={2000} />
      </Form.Item>
      <Button type="primary" htmlType="submit" loading={command.busy} disabled={locked}>Xác nhận tiếp tục xử lý lại</Button>
    </Form></ActionPanel>
  </Card>;
}
