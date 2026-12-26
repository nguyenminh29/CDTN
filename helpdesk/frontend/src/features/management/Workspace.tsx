import { useCallback, useState, type ReactNode } from 'react';
import { Alert, Button, Layout, Space, Typography } from 'antd';
import { ApiClient, errorText, usePolling } from '../../shared/api/client';
import { useSession } from '../auth/session';
import UserForm from './UserForm';
import TaxonomyForm from './TaxonomyForm';
import ResourceForm from './ResourceForm';
import PolicyForm from './PolicyForm';
import ReportSummary from './ReportSummary';
import WorkspaceNav, { type NavItem } from '../../shared/ui/WorkspaceNav';
import Icon from '../../shared/ui/Icon';

function Workload({ client }: { client: ApiClient }) {
  const load = useCallback((signal: AbortSignal) => client.request<{ items: { technician_id: number; workload_minutes: number; active_count: number; horizon_minutes: number; residual_minutes: number; overloaded: boolean }[] }>('/api/v1/technicians/workload', { signal }), [client]);
  const query = usePolling(load);
  return <section><Typography.Title level={3}>Tải công việc hiện tại</Typography.Title>{query.error != null && <Alert type="error" message={errorText(query.error)} />}
    <Button icon={<Icon name="refresh" size={16} />} onClick={() => void query.refresh()} loading={query.loading}>Tải lại workload</Button><div className="management-grid">{query.data?.items.map(row => <article className="management-stat" key={row.technician_id}><span className="stat-icon"><Icon name="clock" size={22} /></span><b>Kỹ thuật viên #{row.technician_id}</b><p>{row.workload_minutes} phút · {row.active_count} việc đang giữ tải</p><p>Khả dụng trong cửa sổ: {row.horizon_minutes} phút · còn {row.residual_minutes} phút</p>{row.overloaded && <Alert type="warning" message="Đang vượt tải · không nhận thêm việc" />}</article>)}</div>{query.data?.items.length === 0 && <p>Chưa có nguồn lực.</p>}</section>;
}

export default function Workspace({ client }: { client: ApiClient }) {
  const { session, authorityError } = useSession();
  const [preferred, setPreferred] = useState('resources');
  if (!session) return null;
  const can = (permission: string) => session.user.permissions.includes(permission);
  const items: (NavItem & { children: ReactNode })[] = [
    ...(can('user.manage') ? [{ key: 'users', label: 'Tài khoản', icon: 'users' as const, children: <UserForm client={client} /> }] : []),
    ...(can('taxonomy.manage') ? [{ key: 'taxonomy', label: 'Danh mục', icon: 'layers' as const, children: <TaxonomyForm client={client} /> }] : []),
    ...(can('resource.manage') ? [{ key: 'resources', label: 'Nguồn lực', icon: 'settings' as const, children: <ResourceForm client={client} /> }] : []),
    ...(can('resource.read') ? [{ key: 'workload', label: 'Tải công việc', icon: 'clock' as const, children: <Workload client={client} /> }] : []),
    ...(can('policy.read') ? [{ key: 'policies', label: 'Policy', icon: 'shield' as const, children: <PolicyForm client={client} /> }] : []),
    ...(can('report.read') ? [{ key: 'reports', label: 'Báo cáo', icon: 'chart' as const, children: <ReportSummary client={client} /> }] : []),
  ];
  const selected = items.some(item => item.key === preferred) ? preferred : items[0]?.key;
  return <Layout className="workspace-layout"><WorkspaceNav label={can('user.manage') ? 'Quản trị hệ thống' : 'Quản lý IT'}
    selected={selected || ''} items={items} onSelect={setPreferred} helpTitle="Quản lý có trách nhiệm">
    Cấu hình nguồn lực và theo dõi hiệu quả theo quyền của bạn. Mọi thay đổi đều được lưu lý do.
  </WorkspaceNav><Layout.Content className="app-content management-workspace"><div className="page-heading"><div><span className="eyebrow">CẤU HÌNH & THEO DÕI</span><Typography.Title level={2}>Quản lý Helpdesk</Typography.Title><p className="muted">Thao tác theo quyền hiện hành của tài khoản. Các thay đổi được lưu cùng người thực hiện và lý do.</p></div></div>
    {authorityError != null && <Alert type="error" showIcon message="Chưa xác minh được quyền hiện hành. Vui lòng tải lại trước khi thay đổi." />}
    <div className="management-section" key={selected}>{items.find(item => item.key === selected)?.children}</div>
    <footer className="workspace-footer">IT Helpdesk<span>Cấu hình và báo cáo theo quyền tài khoản</span></footer>
  </Layout.Content></Layout>;
}
