import { Layout } from 'antd';
import { useSession } from '../features/auth/session';
import Workspace from '../features/supervisor/Workspace';
import AppHeader from '../shared/ui/AppHeader';

export default function SupervisorApp() {
  const { session, logout } = useSession();
  if (!session) return null;
  return <Layout className="app-layout"><AppHeader email={session.user.email} role="Giám sát điều phối" onLogout={logout} /><Workspace client={session.client} /></Layout>;
}
