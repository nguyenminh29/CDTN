import ActionPanel from '../../shared/ui/ActionPanel';
import { useState } from 'react';
import { Alert, Button, Card, Form, Input } from 'antd';
import type { CandidatePage, SupervisorCommand } from './contracts';

export default function EscalationForm({ snapshot, command, checked, refresh }: {
  snapshot: CandidatePage; command: SupervisorCommand; checked: boolean; refresh: () => Promise<unknown>;
}) {
  const [form] = Form.useForm();
  const [editingVersion, setEditingVersion] = useState<number>();
  const [message, setMessage] = useState('');
  const locked = !checked || command.busy || !!command.pending;
  return <Card title="Escalation · Tăng mức giám sát" className="supervisor-panel">
    {message && <Alert type="success" showIcon message={message} />}
    <p>Ghi người hoặc bộ phận cần phối hợp và lý do. Hành động này giữ người phụ trách hiện tại; thay người qua quyết định giao lại.</p>
    <ActionPanel label="Mở tăng mức giám sát" forceOpen={!!command.pending?.path.endsWith('/escalate')}><Form name={`escalate-${snapshot.ticket.id}`} form={form} layout="vertical" disabled={locked}
      onValuesChange={() => setEditingVersion(current => current ?? snapshot.ticket.row_version)} onFinish={async values => {
        const result = await command.execute('escalate', { expected_version: editingVersion ?? snapshot.ticket.row_version,
          action: 'ESCALATE', escalation_target: values.escalation_target.trim(), reason: values.reason.trim() });
        if (result) { setMessage('Đã ghi escalation và người phụ trách tại thời điểm quyết định.');
          form.resetFields(); setEditingVersion(undefined); await refresh(); }
      }}>
      <Form.Item name="escalation_target" label="Người / bộ phận cần phối hợp" rules={[{ required: true, whitespace: true, max: 2000 }]}><Input maxLength={2000} /></Form.Item>
      <Form.Item name="reason" label="Lý do escalation" rules={[{ required: true, whitespace: true, max: 2000 }]}><Input.TextArea rows={3} maxLength={2000} /></Form.Item>
      <Button htmlType="submit" disabled={locked} loading={command.busy}>Ghi escalation</Button>
    </Form></ActionPanel>
  </Card>;
}
