import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Checkbox, Form, Input, InputNumber, Segmented, Space, Table, Typography } from 'antd';
import { ApiClient, errorText, usePolling } from '../../shared/api/client';
import { type Catalog, type Page, useManagementAction } from './contracts';
import { CommandFeedback } from './UserForm';

export default function TaxonomyForm({ client }: { client: ApiClient }) {
  const [kind, setKind] = useState('categories');
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<number>();
  const [editorOpen, setEditorOpen] = useState(false);
  const [success, setSuccess] = useState(false);
  const [form] = Form.useForm();
  const path = '/api/v1/admin/' + kind;
  const load = useCallback((signal: AbortSignal) => client.request<Page<Catalog>>(path + '?page=' + page, { signal }), [client, path, page]);
  const query = usePolling(load);
  const current = query.data?.items.find(row => row.id === selected);
  const action = useManagementAction(client, 'management:catalog', 'taxonomy.manage', query.refresh);
  useEffect(() => { form.resetFields(); form.setFieldsValue(current || { is_active: false }); }, [selected, kind, current?.state_hash, form]);
  useEffect(() => setSuccess(false), [selected, kind]);
  const submit = async (values: Record<string, unknown>) => {
    setSuccess(false);
    const payload = selected ? { name: values.name, is_active: values.is_active, reason: values.reason } : values;
    const result = await action.execute(path + (selected ? '/' + selected : ''), { ...payload, expected_state_hash: current?.state_hash || query.data?.create_state_hash }, selected ? 'PUT' : 'POST');
    if (result) { setSuccess(true); await query.refresh(); }
  };
  return <section><Typography.Title level={3}>Category và skill</Typography.Title><p>ID và code giữ ổn định. Danh mục ngoài bộ phân tích hiện hành được lưu ngừng hoạt động; kích hoạt cần phiên bản tương thích được duyệt.</p><Segmented value={kind} onChange={value => { setSelected(undefined); setEditorOpen(false); setPage(1); setKind(value); }} options={[{ value: 'categories', label: 'Category' }, { value: 'skills', label: 'Skill' }]} />
    {query.error != null && <Alert type="error" message={errorText(query.error)} />}<Space><Button onClick={() => void query.refresh()} loading={query.loading}>Tải lại danh mục</Button><Button disabled={action.busy || !!action.pending} onClick={() => { setSelected(undefined); form.resetFields(); form.setFieldsValue({ is_active: false }); setSuccess(false); setEditorOpen(true); } }>Tạo danh mục</Button></Space>
    <Table rowKey="id" dataSource={query.data?.items} pagination={{ current: page, total: query.data?.total, pageSize: 20, onChange: value => { setSelected(undefined); setEditorOpen(false); setPage(value); } }} columns={[{ title: 'ID', dataIndex: 'id' }, { title: 'Code', dataIndex: 'code' }, { title: 'Tên', dataIndex: 'name' }, { title: 'Trạng thái', render: (_, row: Catalog) => row.is_active ? 'Hoạt động' : 'Ngừng hoạt động' }, { title: '', render: (_, row: Catalog) => <Button disabled={action.busy || !!action.pending} onClick={() => { setSelected(row.id); setEditorOpen(true); }}>Sửa danh mục #{row.id}</Button> }]} />
    <div className="management-form" hidden={!editorOpen && !action.pending} style={{ display: editorOpen || action.pending ? undefined : 'none' }}><Button htmlType="button" disabled={action.busy || !!action.pending} onClick={() => setEditorOpen(false)}>Đóng biểu mẫu</Button><CommandFeedback action={action} />{success && <Alert type="success" message="Đã lưu danh mục." />}<Form form={form} layout="vertical" onFinish={submit} disabled={action.busy || !!action.pending || query.error != null || (selected != null && !current)}>
      {!selected && <><Form.Item name="id" label="ID danh mục mới" rules={[{ required: true }]}><InputNumber min={1} max={2147483647} precision={0} /></Form.Item><Form.Item name="code" label="Code danh mục mới" rules={[{ required: true, pattern: /^[A-Z][A-Z0-9_]{0,63}$/ }]}><Input /></Form.Item></>}
      <Form.Item name="name" label="Tên danh mục" rules={[{ required: true, whitespace: true }]}><Input maxLength={255} /></Form.Item><Form.Item name="is_active" valuePropName="checked"><Checkbox>Danh mục hoạt động</Checkbox></Form.Item><Form.Item name="reason" label="Lý do thay đổi danh mục" rules={[{ required: true, whitespace: true }]}><Input.TextArea maxLength={2000} /></Form.Item><Button type="primary" htmlType="submit" loading={action.busy}>Lưu danh mục</Button>
    </Form>{action.pending && !action.pending.conflict && <Button onClick={() => void action.execute(action.pending!.path, {}, action.pending!.method).then(async result => { if (result) await query.refresh(); })}>Thử lại danh mục</Button>}</div></section>;
}
