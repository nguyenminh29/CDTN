import type { ReactNode } from 'react';
import { Button } from 'antd';
import Icon, { type IconName } from './Icon';

export type NavItem = { key: string; label: string; icon: IconName };

export default function WorkspaceNav({ label, items, selected, onSelect, helpTitle, children }: {
  label: string; items: NavItem[]; selected: string; onSelect: (key: string) => void; helpTitle: string; children: ReactNode;
}) {
  return <aside className="workspace-nav">
    <span className="nav-caption">{label}</span>
    <nav className="nav-items" aria-label={`Điều hướng ${label}`}>
      {items.map(item => <Button key={item.key} type="text" className={selected === item.key ? 'nav-active' : ''}
        aria-current={selected === item.key ? 'page' : undefined} icon={<Icon name={item.icon} size={18} />}
        onClick={() => onSelect(item.key)}>{item.label}</Button>)}
    </nav>
    <div className="nav-help"><Icon name="headset" size={24} /><b>{helpTitle}</b><p>{children}</p></div>
  </aside>;
}
