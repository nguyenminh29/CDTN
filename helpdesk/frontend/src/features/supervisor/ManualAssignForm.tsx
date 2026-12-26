import ActionPanel from '../../shared/ui/ActionPanel';
import { useState } from 'react';
import { Alert, Button, Card, Checkbox, Form, Input, Select } from 'antd';
import type { CandidatePage, SupervisorCommand } from './contracts';

export default function ManualAssignForm({ snapshot, command, checked, refresh }: {
  snapshot: CandidatePage; command: SupervisorCommand; checked: boolean; refresh: () => Promise<unknown>;
}) {
  const [form] = Form.useForm();
  const [message, setMessage] = useState('');
  const [editingVersion, setEditingVersion] = useState<number>();
  const unowned = snapshot.ticket.ticket_status === 'OPEN' && !snapshot.assignment;
  const validated = snapshot.ticket.information_source === 'MANUAL_VALIDATED'
    && snapshot.ticket.validated_revision === snapshot.ticket.input_revision;
  const blockedData = snapshot.review_cases.some(r => r.blocker && !['CRITICAL', 'SLA_RISK', 'SLA_BREACHED'].includes(r.reason_code));
  const locked = !checked || command.busy || !!command.pending || !unowned || !validated || blockedData;
  return <Card title="Giao thủ công cho nhân viên" className="supervisor-panel">
    {message && <Alert type="success" showIcon message={message} />}
    {(!validated || blockedData) && <Alert type="warning" showIcon message="Cần xác thực dữ liệu hiện tại và giải quyết từng blocker thông tin trước khi giao." />}
    {!unowned && <Alert type="info" showIcon message="Giao thủ công chỉ dùng cho OPEN chưa có owner." />}
    <p>Ứng viên theo trang hiện tại. Xem các trang candidates để chọn người đủ skill, ca/nghỉ, phút và slots; server sẽ kiểm tra lại khi giao.</p>
    <ActionPanel label="Mở giao thủ công" forceOpen={!!command.pending?.path.endsWith('/manual-assign')}><Form name={`manual-${snapshot.ticket.id}`} form={form} layout="vertical" disabled={locked}
      onValuesChange={() => setEditingVersion(version => version ?? snapshot.ticket.row_version)} onFinish={async values => {
      const result = await command.execute('manual-assign', { expected_version: editingVersion ?? snapshot.ticket.row_version,
        technician_id: values.technician_id, reason: values.reason, risk_acknowledged: !!values.risk_acknowledged });
      if (result) { setMessage(`Đã lưu phân công #${result.assignment_id}. Nhân viên cần accept trước khi start.`); form.resetFields(); setEditingVersion(undefined); await refresh(); }
    }}>
      <Form.Item name="technician_id" label="Kỹ thuật viên đủ hard constraints" rules={[{ required: true }]}><Select options={snapshot.items.map(c => ({ value: c.technician_id,
        label: `#${c.technician_id} · còn ${c.residual_minutes} phút · ${c.slots} slots${c.resource_eligible ? '' : ` · ${c.exclusion_reasons.join(', ')}`}`, disabled: !c.resource_eligible }))} /></Form.Item>
      <Form.Item name="risk_acknowledged" valuePropName="checked"><Checkbox>Tôi ghi nhận ngoại lệ Critical / nguy cơ trễ hoặc đã quá hạn và chịu trách nhiệm quyết định giao.</Checkbox></Form.Item>
      <Form.Item name="reason" label="Lý do giao và cách xử lý ngoại lệ" rules={[{ required: true, whitespace: true }]}><Input.TextArea rows={3} maxLength={2000} /></Form.Item>
      <Button type="primary" htmlType="submit" disabled={locked} loading={command.busy}>Giao cho nhân viên</Button>
    </Form></ActionPanel>
  </Card>;
}
