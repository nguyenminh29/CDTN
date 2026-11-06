import { useEffect, useState } from 'react';
import { Alert, Button, Card, Empty, Layout, Space, Spin, Typography } from 'antd';
import { getHealth } from './api';

type Connection = 'loading' | 'connected' | 'error';

export default function App() {
  const [attempt, setAttempt] = useState(0);
  const [connection, setConnection] = useState<Connection>('loading');

  useEffect(() => {
    const controller = new AbortController();
    let mounted = true;
    setConnection('loading');
    const timeout = window.setTimeout(() => controller.abort(), 6000);
    getHealth(controller.signal)
      .then(() => { if (mounted) setConnection('connected'); })
      .catch(() => { if (mounted) setConnection('error'); })
      .finally(() => window.clearTimeout(timeout));
    return () => { mounted = false; controller.abort(); window.clearTimeout(timeout); };
  }, [attempt]);

  return (
    <Layout className="app-layout">
      <Layout.Header className="app-header">
        <Typography.Title level={4}>IT Helpdesk</Typography.Title>
      </Layout.Header>
      <Layout.Content className="app-content">
        <Typography.Title level={2}>Không gian làm việc</Typography.Title>
        <Card title="Kết nối hệ thống">
          <div role="status" aria-live="polite">
            {connection === 'loading' && <Space><Spin size="small" />Đang kiểm tra kết nối…</Space>}
            {connection === 'connected' && <Alert type="success" showIcon message="Kết nối thành công" />}
            {connection === 'error' && <Alert type="error" showIcon message="Chưa kết nối được hệ thống"
              description="Vui lòng thử lại sau."
              action={<Button onClick={() => setAttempt(value => value + 1)}>Thử lại</Button>} />}
          </div>
        </Card>
        <Card className="workspace-card"><Empty description="Chưa có nội dung" /></Card>
      </Layout.Content>
    </Layout>
  );
}
