import { Layout } from 'antd';
import { useSession } from '../features/auth/session';
import Workspace from '../features/technician/Workspace';
import AppHeader from '../shared/ui/AppHeader';

export default function TechnicianApp() {
  const { session, logout } = useSession();
  if (!session) return null;
  return <Layout className="app-layout">
    <AppHeader email={session.user.email} role="Kỹ thuật viên" onLogout={logout} />
    <Workspace client={session.client} user={session.user} />
  </Layout>;
}
