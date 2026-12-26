import { useState } from 'react';
import { Alert, Button, Form, Input, Layout, Space, Typography } from 'antd';
import { useSession } from '../features/auth/session';
import Workspace from '../features/requester/Workspace';
import { errorText } from '../shared/api/client';
import AppHeader from '../shared/ui/AppHeader';

export default function RequesterApp() {
  const { session, login, logout, notice } = useSession();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const [form] = Form.useForm();
  const submit = async ({ email, password }: { email: string; password: string }) => {
    setBusy(true); setError(undefined);
    try { await login(email.trim(), password); }
    catch (failure) { setError(failure); }
    finally { setBusy(false); form.resetFields(['password']); }
  };
  return <Layout className="app-layout">
    {session && <AppHeader email={session.user.email} role="Người yêu cầu" onLogout={() => { logout(); setError(undefined); }} />}
    {session ? <Workspace key={session.generation} client={session.client} user={session.user} /> :
      <Layout.Content className="login-layout">
        <div className="login-intro"><span className="eyebrow">KẾT NỐI VỚI ĐỘI NGŨ IT</span>
          <Typography.Title>Để công việc<br />tiếp tục trôi chảy.</Typography.Title>
          <p>Gửi yêu cầu, trao đổi với IT và theo dõi tiến độ xử lý trong một không gian chung.</p>
          <div className="intro-step"><b>01</b> Mô tả vấn đề bạn đang gặp</div>
          <div className="intro-step"><b>02</b> Theo dõi và bổ sung thông tin</div>
          <div className="intro-step"><b>03</b> Kiểm tra và xác nhận kết quả</div>
        </div>
        <section className="login-card"><span className="eyebrow">KHÔNG GIAN REQUESTER</span><Typography.Title level={2}>Đăng nhập</Typography.Title>
          <p className="muted">Dùng tài khoản nội bộ để xem yêu cầu của bạn.</p>
          {notice && <Alert type="info" showIcon message={notice} />}
          {error != null && <Alert type="error" showIcon message={errorText(error)} />}
          <Form form={form} layout="vertical" onFinish={submit} disabled={busy} requiredMark={false}>
            <Form.Item name="email" label="Email" rules={[{ required: true, type: 'email', message: 'Nhập email hợp lệ.' }]}>
              <Input autoComplete="username" size="large" placeholder="ban@congty.vn" />
            </Form.Item>
            <Form.Item name="password" label="Mật khẩu" rules={[{ required: true, message: 'Nhập mật khẩu.' }]}>
              <Input.Password autoComplete="current-password" size="large" />
            </Form.Item>
            <Button type="primary" htmlType="submit" size="large" block loading={busy}>Đăng nhập</Button>
          </Form>
          <p className="session-note">Phiên kết thúc khi tải lại trang, đăng xuất hoặc hết hạn.</p>
        </section>
      </Layout.Content>}
  </Layout>;
}
