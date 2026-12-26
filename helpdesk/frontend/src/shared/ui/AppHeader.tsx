import { Button } from 'antd';
import Icon from './Icon';

export function Brand() {
  return <a className="brand" href="#" onClick={event => event.preventDefault()} aria-label="IT Helpdesk">
    <span className="brand-mark">H</span><span>IT Helpdesk<small>HỖ TRỢ NỘI BỘ</small></span>
  </a>;
}

export default function AppHeader({ email, role, onLogout }: { email: string; role: string; onLogout: () => void }) {
  return <header className="app-header">
    <Brand />
    <span className="header-description">Cổng hỗ trợ CNTT nội bộ</span>
    <div className="header-account">
      <span className="account-avatar" aria-hidden="true">{email.slice(0, 2).toUpperCase()}</span>
      <span className="account-identity"><b>{role}</b><span className="account-email">{email}</span></span>
      <Button type="text" icon={<Icon name="logout" size={16} />} onClick={onLogout}>Đăng xuất</Button>
    </div>
  </header>;
}
