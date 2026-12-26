import { useState } from 'react';
import { Alert, Button, Form, Input, Layout, Space, Typography } from 'antd';
import RequesterApp from './app/RequesterApp';
import TechnicianApp from './app/TechnicianApp';
import SupervisorApp from './app/SupervisorApp';
import ManagementApp from './app/ManagementApp';
import { managementPermissions } from './features/management/contracts';
import { SessionProvider, useSession } from './features/auth/session';
import { errorText } from './shared/api/client';
import { Brand } from './shared/ui/AppHeader';
import Icon from './shared/ui/Icon';

function Login() {
  const { login, notice } = useSession();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const [form] = Form.useForm();
  const submit = async ({ email, password }: { email: string; password: string }) => {
    setBusy(true); setError(undefined);
    try { await login(email.trim(), password); } catch (failure) { setError(failure); }
    finally { setBusy(false); form.resetFields(['password']); }
  };
  return <Layout className="app-layout login-page"><header className="login-header"><Brand /><span>Cổng hỗ trợ CNTT nội bộ</span></header>
    <Layout.Content className="login-layout"><div className="login-intro"><span className="eyebrow">KHÔNG GIAN HỖ TRỢ CNTT</span><Typography.Title>Để công việc<br />tiếp tục trôi chảy.</Typography.Title><p>Gửi yêu cầu, xử lý công việc và giám sát điều phối theo quyền tài khoản của bạn.</p><div className="intro-step"><b>01</b> Tiếp nhận và theo dõi yêu cầu</div><div className="intro-step"><b>02</b> Phối hợp xử lý đúng người phụ trách</div><div className="intro-step"><b>03</b> Kiểm tra và xác nhận kết quả</div></div>
      <section className="login-card"><span className="login-emblem"><Icon name="shield" size={26} /></span><span className="eyebrow">CHÀO MỪNG BẠN TRỞ LẠI</span><Typography.Title level={2}>Đăng nhập</Typography.Title><p className="muted">Không gian làm việc được chọn theo quyền hiện hành.</p>
        {notice && <Alert type="info" showIcon message={notice} />}{error != null && <Alert type="error" showIcon message={errorText(error)} />}
        <Form form={form} layout="vertical" onFinish={submit} disabled={busy} requiredMark={false}><Form.Item name="email" label="Email" rules={[{ required: true, type: 'email', message: 'Nhập email hợp lệ.' }]}><Input autoComplete="username" size="large" /></Form.Item><Form.Item name="password" label="Mật khẩu" rules={[{ required: true, message: 'Nhập mật khẩu.' }]}><Input.Password autoComplete="current-password" size="large" /></Form.Item><Button type="primary" htmlType="submit" size="large" block loading={busy}>Đăng nhập</Button></Form><p className="session-note">Phiên kết thúc khi tải lại trang, đăng xuất hoặc hết hạn.</p>
      </section></Layout.Content></Layout>;
}

function Workspaces() {
  const { session, logout } = useSession();
  const [preferred, setPreferred] = useState('Requester');
  if (!session) return <Login />;
  const available = [
    ...(session.user.permissions.includes('ticket.read_own') ? ['Requester'] : []),
    ...(session.user.permissions.includes('ticket.read_assigned') ? ['Technician'] : []),
    ...(session.user.permissions.includes('dispatch.review') ? ['Supervisor'] : []),
    ...(session.user.roles.some(role => ['IT_MANAGER', 'SYSTEM_ADMINISTRATOR'].includes(role))
      && session.user.permissions.some(permission => managementPermissions.includes(permission)) ? ['Quản lý'] : []),
  ];
  if (!available.length) return <div className="access-ended"><Alert type="warning" showIcon message="Quyền truy cập workspace đã bị thu hồi." /><Button onClick={logout}>Đăng xuất</Button></div>;
  const selected = available.includes(preferred) ? preferred : available[0];
  return <>
    {available.length > 1 && <nav className="workspace-switch" aria-label="Chọn workspace"><Space wrap>
      <span>Không gian làm việc</span>
      {available.map(name => <Button key={name} type={selected === name ? 'primary' : 'default'} onClick={() => setPreferred(name)}>{name}</Button>)}
    </Space></nav>}
    {selected === 'Requester' ? <RequesterApp key={session.generation} /> : selected === 'Technician' ? <TechnicianApp key={session.generation} /> : selected === 'Supervisor' ? <SupervisorApp key={session.generation} /> : <ManagementApp key={session.generation} />}
  </>;
}

export default function App() {
  return <SessionProvider><Workspaces /></SessionProvider>;
}
