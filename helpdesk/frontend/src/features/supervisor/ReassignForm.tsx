import ActionPanel from '../../shared/ui/ActionPanel';
import { useState } from 'react';
import { Alert, Button, Card, Checkbox, Form, Input, InputNumber, Select } from 'antd';
import type { CandidatePage, SupervisorCommand } from './contracts';

export default function ReassignForm({ snapshot, command, checked, refresh }: {
  snapshot: CandidatePage; command: SupervisorCommand; checked: boolean; refresh: () => Promise<unknown>;
}) {
  const [form] = Form.useForm();
  const [editingVersion, setEditingVersion] = useState<number>();
  const [message, setMessage] = useState('');
  const validated = snapshot.ticket.information_source === 'MANUAL_VALIDATED'
    && snapshot.ticket.validated_revision === snapshot.ticket.input_revision;
  const blocked = snapshot.review_cases.some(r => r.blocker && ![
    'TECHNICIAN_UNABLE', 'DATA_CHANGED_AFTER_ASSIGNMENT', 'OVERLOAD', 'CRITICAL', 'SLA_RISK', 'SLA_BREACHED', 'REOPEN_REQUEST',
  ].includes(r.reason_code));
  const locked = !checked || command.busy || !!command.pending || !validated || blocked;
  return <Card title="Giao lại phần việc còn lại" className="supervisor-panel">
    {message && <Alert type="success" showIcon message={message} />}
    {(!validated || blocked) && <Alert type="warning" showIcon message="Xác thực dữ liệu hiện tại và giải quyết blocker thông tin trước khi giao lại." />}
    <p>Xác nhận số phút còn lại, người nhận và lý do. Khi chọn cùng người, phần việc cũ được thay thế khi kiểm phút và slots. Người nhận cần accept rồi start lại.</p>
    <ActionPanel label="Mở giao lại" forceOpen={!!command.pending?.path.endsWith('/reassign')}><Form name={`reassign-${snapshot.ticket.id}`} form={form} layout="vertical" disabled={locked}
      onValuesChange={() => setEditingVersion(current => current ?? snapshot.ticket.row_version)} onFinish={async values => {
        const result = await command.execute('reassign', { expected_version: editingVersion ?? snapshot.ticket.row_version,
          technician_id: values.technician_id, remaining_minutes: values.remaining_minutes,
          reason: values.reason.trim(), risk_acknowledged: !!values.risk_acknowledged });
        if (result) { setMessage(`Đã lưu giao lại #${result.assignment_id}. Người nhận cần accept trước khi start.`);
          form.resetFields(); setEditingVersion(undefined); await refresh(); }
      }}>
      <Form.Item name="technician_id" label="Người nhận phần việc còn lại" rules={[{ required: true }]}><Select options={snapshot.items.map(c => ({
        value: c.technician_id, label: `#${c.technician_id}${c.technician_id === snapshot.assignment?.technician_id ? ' · Người hiện tại' : ''} · hiện còn ${c.residual_minutes} phút / ${c.slots} slots`,
      }))} /></Form.Item>
      <Form.Item name="remaining_minutes" label="Supervisor xác nhận remaining (phút)" rules={[{ required: true }, { type: 'integer', min: 1, max: Number.MAX_SAFE_INTEGER }]}>
        <InputNumber min={1} precision={0} max={Number.MAX_SAFE_INTEGER} addonAfter="phút" style={{ width: '100%' }} />
      </Form.Item>
      <Form.Item name="risk_acknowledged" valuePropName="checked"><Checkbox>Tôi ghi nhận ngoại lệ Critical / nguy cơ trễ hoặc đã quá hạn và chịu trách nhiệm quyết định giao lại.</Checkbox></Form.Item>
      <Form.Item name="reason" label="Lý do giao lại" rules={[{ required: true, whitespace: true, max: 2000 }]}><Input.TextArea rows={3} maxLength={2000} /></Form.Item>
      <p className="muted">Nguồn lực sẽ được kiểm tra lại khi quyết định; nếu không hợp lệ, người phụ trách và toàn bộ trạng thái trước đó được giữ.</p>
      <Button htmlType="submit" type="primary" disabled={locked} loading={command.busy}>Xác nhận giao lại</Button>
    </Form></ActionPanel>
  </Card>;
}
