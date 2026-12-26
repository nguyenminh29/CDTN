import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Checkbox, Form, Input, InputNumber, Select, Space, Table, Tabs, Typography } from 'antd';
import { ApiClient, errorText, usePolling } from '../../shared/api/client';
import { type Configuration, type Resource, useManagementAction } from './contracts';
import { CommandFeedback } from './UserForm';

export default function ResourceForm({ client }: { client: ApiClient }) {
  const [selected, setSelected] = useState<number>();
  const [kind, setKind] = useState('capacity');
  const [success, setSuccess] = useState(false);
  const [form] = Form.useForm();
  const load = useCallback((signal: AbortSignal) => client.request<Configuration>('/api/v1/admin/technicians', { signal }), [client]);
  const query = usePolling(load);
  const current = query.data?.items.find(row => row.technician_id === selected);
  const action = useManagementAction(client, 'management:resource', 'resource.manage', query.refresh);
  useEffect(() => { form.resetFields(); if (current) form.setFieldsValue({ ...current, ...current.availability, skills: current.skills.map(({ skill_id, level }) => ({ skill_id, level })) }); }, [selected, kind, current?.resource_version, form]);
  useEffect(() => setSuccess(false), [selected, kind]);
  const submit = async (values: Record<string, unknown>) => {
    if (!current) return;
    setSuccess(false);
    let data: Record<string, unknown> = kind === 'capacity' ? { capacity_minutes: values.capacity_minutes, max_active: values.max_active } : kind === 'skills' ? { skills: values.skills || [] } : { available: values.available, timezone: values.timezone, weekdays: values.weekdays, start: values.start, end: values.end, leave_from: values.leave_from || null, leave_to: values.leave_to || null };
    data = { ...data, expected_version: current.resource_version, reason: values.reason };
    const result = await action.execute('/api/v1/technicians/' + selected + '/' + kind, data, 'PUT');
    if (result) { setSuccess(true); await query.refresh(); }
  };
  return <section><Typography.Title level={3}>Cấu hình nguồn lực</Typography.Title><p>Capacity và ca làm việc dùng phút. Thay đổi không xóa workload, assignment hoặc trách nhiệm hiện có.</p>{query.error != null && <Alert type="error" message={errorText(query.error)} />}<Button onClick={() => void query.refresh()} loading={query.loading}>Tải lại nguồn lực</Button>
    <Table rowKey="technician_id" dataSource={query.data?.items} pagination={false} columns={[{ title: 'Kỹ thuật viên', render: (_, row: Resource) => row.display_name + ' · ' + row.email }, { title: 'Capacity (phút)', dataIndex: 'capacity_minutes' }, { title: 'Số việc tối đa', dataIndex: 'max_active' }, { title: 'Khả dụng thủ công', render: (_, row: Resource) => row.available ? 'Có' : 'Không' }, { title: 'Tài khoản / vai trò', render: (_, row: Resource) => row.account_active && row.technician_role ? 'Hiệu lực' : 'Không hiệu lực' }, { title: '', render: (_, row: Resource) => <Button onClick={() => setSelected(row.technician_id)}>Cấu hình #{row.technician_id}</Button> }]} />
    {current && <div className="management-form"><Button disabled={action.busy || !!action.pending} onClick={() => setSelected(undefined)}>Đóng cấu hình</Button><Typography.Title level={4}>{current.display_name}</Typography.Title><Tabs className="resource-tabs" activeKey={kind} onChange={setKind} items={[{ key: 'capacity', label: 'Capacity và số việc' }, { key: 'availability', label: 'Khả dụng và ca' }, { key: 'skills', label: 'Xác nhận skill' }]} /><CommandFeedback action={action} />{success && <Alert type="success" message="Đã lưu cấu hình nguồn lực." />}
      <Form form={form} layout="vertical" onFinish={submit} disabled={action.busy || !!action.pending || query.error != null}>
        {kind === 'capacity' && <><Form.Item name="capacity_minutes" label="Capacity (phút)" rules={[{ required: true }]}><InputNumber min={0} precision={0} /></Form.Item><Form.Item name="max_active" label="Số việc tối đa" rules={[{ required: true }]}><InputNumber min={0} precision={0} /></Form.Item></>}
        {kind === 'availability' && <><Form.Item name="available" valuePropName="checked"><Checkbox>Cho phép nhận việc</Checkbox></Form.Item><Form.Item name="timezone" label="Múi giờ ca" rules={[{ required: true }]}><Input /></Form.Item><Form.Item name="weekdays" label="Ngày làm việc" rules={[{ required: true }]}><Select mode="multiple" options={['Thứ hai', 'Thứ ba', 'Thứ tư', 'Thứ năm', 'Thứ sáu', 'Thứ bảy', 'Chủ nhật'].map((label, value) => ({ label, value }))} /></Form.Item><Space wrap><Form.Item name="start" label="Bắt đầu ca (HH:mm)" rules={[{ required: true }]}><Input /></Form.Item><Form.Item name="end" label="Kết thúc ca (HH:mm)" rules={[{ required: true }]}><Input /></Form.Item></Space><Form.Item name="leave_from" label="Nghỉ từ (ISO 8601 có múi giờ, hoặc để trống)"><Input /></Form.Item><Form.Item name="leave_to" label="Nghỉ đến (ISO 8601 có múi giờ, hoặc để trống)"><Input /></Form.Item></>}
        {kind === 'skills' && <><p>Mức 1–5 theo rubric; không tự xác nhận kỹ năng của chính mình.</p><Form.List name="skills">{(fields, { add, remove }) => <>{fields.map(field => <Space wrap className="management-skill-row" key={field.key} align="baseline"><Form.Item name={[field.name, 'skill_id']} rules={[{ required: true }]}><Select aria-label="Skill" style={{ width: 220 }} options={query.data?.skills.map(skill => ({ value: skill.id, label: skill.code }))} /></Form.Item><Form.Item name={[field.name, 'level']} rules={[{ required: true }]}><InputNumber aria-label="Mức skill" min={1} max={5} precision={0} /></Form.Item><Button onClick={() => remove(field.name)}>Bỏ skill</Button></Space>)}<Button onClick={() => add({ level: 1 })}>Thêm skill</Button></>}</Form.List></>}
        <Form.Item name="reason" label="Lý do thay đổi nguồn lực" rules={[{ required: true, whitespace: true }]}><Input.TextArea maxLength={2000} /></Form.Item><Button type="primary" htmlType="submit" loading={action.busy}>Lưu nguồn lực</Button>
      </Form></div>}{action.pending && !action.pending.conflict && <Button onClick={() => void action.execute(action.pending!.path, {}, action.pending!.method).then(async result => { if (result) await query.refresh(); })}>Thử lại nguồn lực</Button>}
  </section>;
}
