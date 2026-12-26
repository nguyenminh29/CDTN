import { Layout } from 'antd';
import { useSession } from '../features/auth/session';
import Workspace from '../features/management/Workspace';
import AppHeader from '../shared/ui/AppHeader';

export default function ManagementApp() {
  const { session, logout } = useSession();
  if (!session) return null;
  return <Layout className="app-layout"><AppHeader email={session.user.email} role={session.user.permissions.includes('user.manage') ? 'Quản trị hệ thống' : 'Quản lý IT'} onLogout={logout} /><Workspace client={session.client} /></Layout>;
}
