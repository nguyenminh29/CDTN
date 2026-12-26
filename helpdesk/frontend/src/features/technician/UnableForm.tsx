import ActionPanel from '../../shared/ui/ActionPanel';
import { useState } from 'react';
import { Button, Card, Form, Input } from 'antd';

export default function UnableForm({ version, enabled, submit }: {
  version: number; enabled: boolean; submit: (payload: { expected_version: number; reason: string }) => Promise<boolean>;
}) {
  const [form] = Form.useForm();
  const [editingVersion, setEditingVersion] = useState<number>();
  return <Card title="Báo không thể xử lý" className="technician-actions">
    <p>Supervisor sẽ xem xét lý do. Bạn vẫn là người phụ trách và phần việc còn lại tiếp tục được giữ đến quyết định hợp lệ.</p>
    <ActionPanel label="Báo không thể xử lý" forceOpen={false}><Form form={form} name="unable" layout="vertical" disabled={!enabled}
      onValuesChange={() => setEditingVersion(current => current ?? version)} onFinish={async values => {
        if (await submit({ expected_version: editingVersion ?? version, reason: values.reason.trim() })) {
          form.resetFields(); setEditingVersion(undefined);
        }
      }}>
      <Form.Item name="reason" label="Lý do không thể xử lý" rules={[{ required: true, whitespace: true, max: 2000 }]}>
        <Input.TextArea rows={3} maxLength={2000} />
      </Form.Item>
      <Button htmlType="submit" disabled={!enabled}>Gửi báo không thể xử lý</Button>
    </Form></ActionPanel>
  </Card>;
}
