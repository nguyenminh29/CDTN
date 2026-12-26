import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Checkbox, Form, Input, Select, Space, Table, Typography } from 'antd';
import { ApiClient, errorText, usePolling } from '../../shared/api/client';
import { type Account, type Page, roleNames, useManagementAction } from './contracts';

export function CommandFeedback({ action }: { action: ReturnType<typeof useManagementAction> }) {
  return <>{action.error != null && <Alert type="error" showIcon message={errorText(action.error)} />}{action.pending && !action.pending.conflict && <Alert type="warning" message="Kết quả chưa được xác nhận. Thử lại sẽ gửi cùng yêu cầu đã lưu." />}{action.pending?.conflict && <Space direction="vertical"><Alert type="warning" message="Dữ liệu đã thay đổi. Tải và xem lại hiện trạng trước một thao tác mới." /><Button onClick={() => void action.review()}>Tải hiện trạng mới</Button><Button disabled={!action.reviewReady} onClick={action.acknowledge}>Đã xem lại hiện trạng</Button></Space>}</>;
}

export default function UserForm({ client }: { client: ApiClient }) {
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<number>();
  const [editorOpen, setEditorOpen] = useState(false);
  const [success, setSuccess] = useState(false);
  const [form] = Form.useForm();
  const load = useCallback((signal: AbortSignal) => client.request<Page<Account>>('/api/v1/admin/users?page=' + page, { signal }), [client, page]);
  const query = usePolling(load);
  const current = query.data?.items.find(row => row.id === selected);
  const action = useManagementAction(client, 'management:user', 'user.manage', query.refresh);
  useEffect(() => { form.resetFields(); form.setFieldsValue(current ? { ...current, password: '' } : { roles: ['REQUESTER'], is_active: true }); }, [selected, current?.state_hash, form]);
  useEffect(() => setSuccess(false), [selected]);
  const submit = async (values: Record<string, unknown>) => {
    setSuccess(false);
    const payload: Record<string, unknown> = { ...values, expected_state_hash: current?.state_hash || query.data?.create_state_hash };
    if (!values.password) delete payload.password;
    if (!selected) delete payload.is_active;
    const result = await action.execute('/api/v1/admin/users' + (selected ? '/' + selected : ''), payload, selected ? 'PUT' : 'POST');
    form.resetFields(['password']);
    if (result) { setSuccess(true); await query.refresh(); }
  };
  return <section><Typography.Title level={3}>Tài khoản và vai trò</Typography.Title><p>Một người có thể kiêm nhiều vai trò. Bỏ vai trò hoặc ngừng tài khoản giữ lịch sử và trách nhiệm đã giao.</p>
    {query.error != null && <Alert type="error" message={errorText(query.error)} />}<Space><Button onClick={() => void query.refresh()} loading={query.loading}>Tải lại tài khoản</Button><Button disabled={action.busy || !!action.pending} onClick={() => { setSelected(undefined); form.resetFields(); form.setFieldsValue({ roles: ['REQUESTER'], is_active: true }); setSuccess(false); setEditorOpen(true); } }>Tạo tài khoản</Button></Space>
    <Table rowKey="id" dataSource={query.data?.items} loading={query.loading} pagination={{ current: page, total: query.data?.total, pageSize: 20, onChange: value => { setSelected(undefined); setEditorOpen(false); setPage(value); } }} columns={[{ title: 'Tài khoản', dataIndex: 'email' }, { title: 'Tên', dataIndex: 'display_name' }, { title: 'Vai trò', render: (_, row: Account) => row.roles.map(role => roleNames[role]).join(', ') }, { title: 'Trạng thái', render: (_, row: Account) => row.is_active ? 'Hoạt động' : 'Ngừng hoạt động' }, { title: '', render: (_, row: Account) => <Button disabled={action.busy || !!action.pending} onClick={() => { setSelected(row.id); setEditorOpen(true); }}>Sửa #{row.id}</Button> }]} />
    <div className="management-form" hidden={!editorOpen && !action.pending} style={{ display: editorOpen || action.pending ? undefined : 'none' }}><Button htmlType="button" disabled={action.busy || !!action.pending} onClick={() => setEditorOpen(false)}>Đóng biểu mẫu</Button><Typography.Title level={4}>{selected ? 'Cập nhật tài khoản #' + selected : 'Tạo tài khoản'}</Typography.Title><CommandFeedback action={action} />{success && <Alert type="success" message="Đã lưu tài khoản." />}
      <Form form={form} layout="vertical" onFinish={submit} disabled={action.busy || !!action.pending || query.error != null || (selected != null && !current)}>
        <Form.Item name="email" label="Email tài khoản" rules={[{ required: true, type: 'email' }]}><Input autoComplete="off" /></Form.Item><Form.Item name="display_name" label="Tên hiển thị" rules={[{ required: true, whitespace: true }]}><Input maxLength={255} /></Form.Item>
        <Form.Item name="roles" label="Vai trò"><Select mode="multiple" options={Object.entries(roleNames).map(([value, label]) => ({ value, label }))} /></Form.Item>
        {selected && <Form.Item name="is_active" valuePropName="checked"><Checkbox>Tài khoản hoạt động</Checkbox></Form.Item>}
        <Form.Item name="password" label={selected ? 'Mật khẩu mới (để trống để giữ nguyên)' : 'Mật khẩu ban đầu'} rules={[{ required: !selected, min: 12, max: 255 }]}><Input.Password autoComplete="new-password" /></Form.Item>
        <Form.Item name="reason" label="Lý do thay đổi tài khoản" rules={[{ required: true, whitespace: true }]}><Input.TextArea maxLength={2000} /></Form.Item><Button type="primary" htmlType="submit" loading={action.busy}>Lưu tài khoản</Button>
      </Form>{action.pending && !action.pending.conflict && <Button loading={action.busy} onClick={() => void action.execute(action.pending!.path, {}, action.pending!.method).then(async result => { if (result) await query.refresh(); })}>Thử lại tài khoản</Button>}
    </div></section>;
}
