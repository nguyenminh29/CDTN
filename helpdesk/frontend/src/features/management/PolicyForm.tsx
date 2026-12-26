import { useCallback, useState } from 'react';
import { Alert, Button, Form, Input, Space, Table, Typography } from 'antd';
import { ApiClient, errorText, usePolling } from '../../shared/api/client';
import { useSession } from '../auth/session';
import { type Policy, useManagementAction } from './contracts';
import { CommandFeedback } from './UserForm';

export default function PolicyForm({ client }: { client: ApiClient }) {
  const { session } = useSession();
  const [form] = Form.useForm();
  const [editorOpen, setEditorOpen] = useState(false);
  const [selected, setSelected] = useState<number>();
  const [parseError, setParseError] = useState(false);
  const [success, setSuccess] = useState(false);
  const load = useCallback((signal: AbortSignal) => client.request<{ items: Policy[] }>('/api/v1/policies', { signal }), [client]);
  const query = usePolling(load);
  const action = useManagementAction(client, 'management:policy', 'policy.manage', query.refresh);
  const canManage = session?.user.permissions.includes('policy.manage');
  const current = query.data?.items.find(row => row.id === selected);
  const submit = async ({ config, reason }: { config: string; reason: string }) => {
    setSuccess(false);
    let parsed: unknown;
    try { parsed = JSON.parse(config); setParseError(false); } catch { setParseError(true); return; }
    const result = await action.execute('/api/v1/policies', { config: parsed, reason });
    if (result) { setSuccess(true); await query.refresh(); }
  };
  const activate = async () => {
    if (!current) return;
    setSuccess(false);
    const { reason } = await form.validateFields(['reason']);
    const result = await action.execute('/api/v1/policies/' + current.id + '/activate', { expected_version: current.row_version, reason });
    if (result) { setSuccess(true); await query.refresh(); }
  };
  return <section><Typography.Title level={3}>Policy phiên bản</Typography.Title><p>Bản đã kích hoạt được giữ nguyên. Sao chép cấu hình, đặt version mới rồi tạo bản nháp; chỉ bản nháp hợp lệ mới được kích hoạt. Ticket cũ giữ policy và deadline của mình.</p>{query.error != null && <Alert type="error" message={errorText(query.error)} />}<Button onClick={() => void query.refresh()} loading={query.loading}>Tải lại policy</Button>{canManage && <Button disabled={action.busy || !!action.pending} onClick={() => { setSelected(undefined); form.resetFields(); setParseError(false); setSuccess(false); setEditorOpen(true); }}>Tạo policy mới</Button>}
    <Table rowKey="id" dataSource={query.data?.items} pagination={false} columns={[{ title: 'Version', dataIndex: 'version' }, { title: 'Trạng thái', dataIndex: 'status' }, { title: '', render: (_, row: Policy) => <Button disabled={action.busy || !!action.pending} onClick={() => { setEditorOpen(true); setSelected(row.id); form.setFieldsValue({ config: JSON.stringify(row.config_json, null, 2) }); }}>Xem policy #{row.id}</Button> }]} />
    <div hidden={!editorOpen && !action.pending} style={{ display: editorOpen || action.pending ? undefined : 'none' }}><Button disabled={action.busy || !!action.pending} onClick={() => setEditorOpen(false)}>Đóng policy</Button>
    {current && <p>Đang xem {current.version} · {current.status}</p>}<CommandFeedback action={action} />{parseError && <Alert type="error" message="Cấu hình phải là JSON hợp lệ." />}{success && <Alert type="success" message="Đã lưu thao tác policy." />}
    <Form form={form} layout="vertical" onFinish={submit} disabled={!canManage || action.busy || !!action.pending || query.error != null}><Form.Item name="config" label="Cấu hình policy (JSON)" rules={[{ required: true }]}><Input.TextArea rows={14} readOnly={!canManage} /></Form.Item>{canManage && <><Form.Item name="reason" label="Lý do thay đổi policy" rules={[{ required: true, whitespace: true }]}><Input.TextArea maxLength={2000} /></Form.Item><Space><Button type="primary" htmlType="submit" loading={action.busy}>Tạo version policy</Button><Button disabled={current?.status !== 'DRAFT'} onClick={() => void activate()}>Kích hoạt bản nháp</Button></Space></>}</Form>
    {action.pending && !action.pending.conflict && <Button onClick={() => void action.execute(action.pending!.path, {}, action.pending!.method).then(async result => { if (result) await query.refresh(); })}>Thử lại policy</Button>}
  </div></section>;
}
