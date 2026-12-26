import ActionPanel from '../../shared/ui/ActionPanel';
import { useEffect, useState } from 'react';
import { Alert, Button, Card, Checkbox, Form, Input, InputNumber, Select, Space } from 'antd';
import type { CandidatePage, SupervisorCommand } from './contracts';

type Skill = { skill_id: number; min_level: number; mandatory: boolean; importance: number };
type Values = { action: string; category: string; impact: string; urgency: string; estimated_minutes: number;
  skills: Skill[]; resolved_reasons?: string[]; reason: string; question: string };
const informationReasons = new Set(['INCOMPLETE_INFO', 'AMBIGUOUS', 'OTHER', 'UNKNOWN_SKILL', 'TEXT_TOO_LONG',
  'POSSIBLE_MULTI_ISSUE', 'URGENCY_CONFLICT', 'LOW_SCORE', 'LOW_MARGIN', 'NLP_ERROR', 'CRITICAL']);

export default function ReviewForm({ snapshot, command, checked, refresh }: {
  snapshot: CandidatePage; command: SupervisorCommand; checked: boolean; refresh: () => Promise<unknown>;
}) {
  const [form] = Form.useForm<Values>();
  const action = Form.useWatch('action', form) || 'VALIDATE';
  const [message, setMessage] = useState('');
  const [editingVersion, setEditingVersion] = useState<number>();
  const current = snapshot.ticket;
  useEffect(() => {
    if (!form.isFieldsTouched() && !command.pending) form.setFieldsValue({ action: 'VALIDATE', category: current.category_code || undefined,
      impact: current.impact, urgency: current.urgency, estimated_minutes: current.estimated_minutes || undefined,
      skills: current.required_skills.map(s => ({ skill_id: s.skill_id, min_level: s.min_level, mandatory: s.mandatory, importance: s.importance })), resolved_reasons: [] });
  }, [current.row_version, command.pending?.key, form]);
  const locked = !checked || command.busy || !!command.pending;
  const correction = action === 'CORRECT' || action === 'CORRECT_AND_VALIDATE';
  const requestInfo = action === 'REQUEST_INFO';
  const reasons = [...new Set(snapshot.review_cases.map(r => r.reason_code))];
  const submit = async (values: Values) => {
    let payload: Record<string, unknown> = { expected_version: editingVersion ?? current.row_version, reason: values.reason };
    if (requestInfo) payload = { ...payload, question: values.question };
    else {
      payload = { ...payload, action, resolved_reasons: values.resolved_reasons || [] };
      if (correction) payload.changes = { category: values.category, impact: values.impact, urgency: values.urgency,
        estimated_minutes: values.estimated_minutes, required_skills: values.skills.map(s => ({ ...s,
          code: snapshot.form_options.skills.find(option => option.id === s.skill_id)?.code,
          source: 'MANUAL', evidence: values.reason })) };
    }
    const result = await command.execute(requestInfo ? 'request-info' : 'review-decision', payload);
    if (result) {
      setMessage(requestInfo ? 'Đã gửi câu hỏi công khai. Reason được giữ trong audit nội bộ.' : `Đã ${action}. Các blocker còn lại tiếp tục chặn tự giao.`);
      form.resetFields(); setEditingVersion(undefined); await refresh();
    }
  };
  return <Card title="Xem xét và xác thực dữ liệu" className="supervisor-panel">
    {message && <Alert type="success" showIcon message={message} />}
    <p>Xác thực chỉ xác nhận dữ liệu. Critical, SLA và các blocker còn mở vẫn phải qua gate hoặc quyết định ngoại lệ.</p>
    <ActionPanel label="Mở xem xét và xác thực" forceOpen={!!command.pending && (command.pending.path.endsWith('/request-info') || (command.pending.path.endsWith('/review-decision') && JSON.parse(command.pending.body).action !== 'RESUME_REOPEN'))}><Form name={`review-${current.id}`} form={form} layout="vertical" onFinish={submit} disabled={locked}
      onValuesChange={() => setEditingVersion(version => version ?? current.row_version)} initialValues={{ action: 'VALIDATE', resolved_reasons: [] }}>
      <Form.Item name="action" label="Hành động" rules={[{ required: true }]}><Select options={current.ticket_status === 'RESOLVED' ? [{ value: 'VALIDATE', label: 'Xác thực thông tin hiện có để xử lý lại' }] : [
        { value: 'CORRECT', label: 'CORRECT · Sửa dữ liệu, bỏ xác thực cũ' },
        { value: 'VALIDATE', label: 'VALIDATE · Xác thực dữ liệu hiện tại' },
        { value: 'CORRECT_AND_VALIDATE', label: 'CORRECT_AND_VALIDATE · Sửa và xác thực' },
        { value: 'REQUEST_INFO', label: 'Yêu cầu bổ sung thông tin' },
      ]} /></Form.Item>
      {correction && <>
        <Form.Item name="category" label="Category hiệu lực" rules={[{ required: true }]}><Select options={snapshot.form_options.categories.map(c => ({ value: c.code, label: `${c.code} · ${c.name}` }))} /></Form.Item>
        <Space wrap><Form.Item name="impact" label="Impact" rules={[{ required: true }]}><Select style={{ width: 150 }} options={['LOW', 'MEDIUM', 'HIGH'].map(value => ({ value }))} /></Form.Item>
          <Form.Item name="urgency" label="Urgency" rules={[{ required: true }]}><Select style={{ width: 150 }} options={['LOW', 'MEDIUM', 'HIGH'].map(value => ({ value }))} /></Form.Item>
          <Form.Item name="estimated_minutes" label="Ước lượng (phút)" rules={[{ required: true }]}><InputNumber min={1} precision={0} /></Form.Item></Space>
        <Form.List name="skills" rules={[{ validator: async (_, skills: Skill[]) => { if (!skills?.some(s => s.mandatory)) throw new Error('Cần ít nhất một skill bắt buộc.'); } }]}>{(fields, { add, remove }, { errors }) => <>
          {fields.map(field => <Space key={field.key} wrap align="start" className="review-skill-row">
            <Form.Item name={[field.name, 'skill_id']} label="Skill" rules={[{ required: true }]}><Select style={{ width: 220 }} options={snapshot.form_options.skills.map(s => ({ value: s.id, label: s.code }))} /></Form.Item>
            <Form.Item name={[field.name, 'min_level']} label="Mức tối thiểu" rules={[{ required: true }]}><InputNumber min={1} max={5} precision={0} /></Form.Item>
            <Form.Item name={[field.name, 'importance']} label="Trọng số" rules={[{ required: true }]}><InputNumber min={0.01} /></Form.Item>
            <Form.Item name={[field.name, 'mandatory']} valuePropName="checked" label="Yêu cầu"><Checkbox>Bắt buộc</Checkbox></Form.Item>
            <Button onClick={() => remove(field.name)}>Bỏ skill</Button>
          </Space>)}<Form.ErrorList errors={errors} /><Button onClick={() => add({ min_level: 3, mandatory: true, importance: 1 })}>Thêm skill</Button>
        </>}</Form.List>
      </>}
      {requestInfo ? <Form.Item name="question" label="Câu hỏi công khai cho requester" rules={[{ required: true, whitespace: true }]}><Input.TextArea rows={3} maxLength={20000} /></Form.Item>
        : <Form.Item name="resolved_reasons" label="Từng reason đã giải quyết (không chọn đồng nghĩa còn mở)"><Checkbox.Group disabled={current.ticket_status === 'RESOLVED'} options={reasons.map(value => ({ value, label: value,
          disabled: !informationReasons.has(value) || (value === 'CRITICAL' && action === 'VALIDATE' && current.priority === 'P1_CRITICAL') }))} /></Form.Item>}
      <Form.Item name="reason" label="Lý do quyết định · audit nội bộ" rules={[{ required: true, whitespace: true }]}><Input.TextArea rows={3} maxLength={2000} /></Form.Item>
      <Button type="primary" htmlType="submit" loading={command.busy} disabled={locked}>Thực hiện quyết định</Button>
    </Form></ActionPanel>
  </Card>;
}
