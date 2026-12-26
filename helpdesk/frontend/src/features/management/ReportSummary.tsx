import { useCallback } from 'react';
import { Alert, Button, Collapse, Descriptions, Empty, Skeleton, Table, Typography } from 'antd';
import { ApiClient, errorText, usePolling } from '../../shared/api/client';
import Icon from '../../shared/ui/Icon';

type Metrics = Record<string, number | null>;
type Context = { as_of: string; window_start: string; window_end: string; measurement_source: string };
type Dispatch = Context & { creation_cohort: Metrics; assignment_records: Metrics; run_creation_cohort: Metrics; run_solver_statuses: Metrics };
type Sla = Context & { due_cohort: Metrics; current_snapshot: Metrics; deadline_coverage: Metrics; risk_proxy: Metrics };
const present = (v: number | null | undefined): v is number => typeof v === 'number' && Number.isFinite(v);
const number = (v: number | null | undefined) => present(v) ? v.toLocaleString('vi-VN') : 'Chưa có mẫu';
const percent = (v: number | null | undefined) => present(v) ? (v * 100).toLocaleString('vi-VN', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '%' : 'Chưa có mẫu';
const utc = (value: string) => {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat('vi-VN', { timeZone: 'UTC', dateStyle: 'short', timeStyle: 'medium' }).format(date) + ' UTC';
};
type Bar = { label: string; value: number | null; tone?: string };
function Bars({ title, note, rows, scale }: { title: string; note: string; rows: Bar[]; scale?: number | null }) {
  const maximum = present(scale) && scale > 0 ? scale : Math.max(1, ...rows.map(row => present(row.value) ? row.value : 0));
  return <figure className="report-chart"><figcaption><h4>{title}</h4><p>{note}</p></figcaption>
    {rows.length && scale !== 0 ? <div className="report-bars">{rows.map(row => <div className="report-bar-row" key={row.label}>
      <div className="report-bar-label"><span>{row.label}</span><b>{number(row.value)}</b></div>
      <div className="report-bar-track" aria-hidden="true"><span className={row.tone || 'blue'} style={{ width: `${present(row.value) ? Math.max(0, Math.min(100, row.value / maximum * 100)) : 0}%` }} /></div>
    </div>)}</div> : <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Chưa có mẫu trong cửa sổ này." />}
  </figure>;
}
function Stat({ label, value, note, icon }: { label: string; value: string; note: string; icon: 'ticket' | 'check' | 'clock' | 'chart' }) {
  return <article className="report-stat"><span className="stat-icon"><Icon name={icon} size={22} /></span><span>{label}</span><strong>{value}</strong><small>{note}</small></article>;
}
export default function ReportSummary({ client }: { client: ApiClient }) {
  const load = useCallback(async (signal: AbortSignal) => {
    const [dispatch, sla] = await Promise.all([client.request<Dispatch>('/api/v1/reports/dispatch', { signal }), client.request<Sla>('/api/v1/reports/sla', { signal })]);
    return { dispatch, sla };
  }, [client]);
  const query = usePolling(load);
  const d = query.data?.dispatch, s = query.data?.sla;
  const metrics = d && s ? [
    ['Ticket tạo trong cửa sổ', number(d.creation_cohort.ticket_count)],
    ['Đã có phân công được lưu', `${number(d.creation_cohort.assigned_ticket_count)}/${number(d.creation_cohort.ticket_count)} · ${percent(d.creation_cohort.assigned_rate)}`],
    ['Đang chờ nguồn lực (cohort tạo)', number(d.creation_cohort.queued_ticket_count)],
    ['Lượt phân công AUTO / MANUAL', `${number(d.assignment_records.auto)} / ${number(d.assignment_records.manual)}`],
    ['AUTO có run COMMITTED', number(d.assignment_records.auto_committed)],
    ['Ticket đến hạn trong cửa sổ (mẫu số SLA)', number(s.due_cohort.ticket_count)],
    ['Đã hoàn tất đúng hạn / trễ hạn', `${number(s.due_cohort.completed_on_time_count)} / ${number(s.due_cohort.completed_late_count)}`],
    ['Đến hạn còn nhu cầu xử lý', number(s.due_cohort.current_demand_count)],
    ['Trễ hạn trên toàn cohort đến hạn', `${number(s.due_cohort.missed_deadline_count)}/${number(s.due_cohort.ticket_count)} · ${percent(s.due_cohort.missed_deadline_rate)}`],
    ['Tỷ lệ đúng hạn trên toàn cohort đến hạn', percent(s.due_cohort.on_time_rate)],
    ['Chờ xử lý lại trong cohort đến hạn', number(s.due_cohort.pending_reopen_count)],
    ['Gần hạn / quá hạn ở snapshot hiện tại', `${number(s.current_snapshot.near_deadline_count)} / ${number(s.current_snapshot.breached_count)}`],
    ['Thiếu deadline / deadline không hợp lệ', `${number(s.deadline_coverage.missing_deadline_count)} / ${number(s.deadline_coverage.invalid_deadline_count)}`],
    ['Risk ước lượng đang mở (tách khỏi trễ thực tế)', number(s.risk_proxy.open_risk_proxy_ticket_count)],
    ['Phút trễ trung bình trên ticket hoàn tất trễ', number(s.due_cohort.late_completed_mean_minutes)],
  ].map(([label, value]) => ({ label, value })) : [];
  const rate = d?.creation_cohort.assigned_rate;
  const hasAssignmentSample = !!d && present(d.creation_cohort.ticket_count) && d.creation_cohort.ticket_count > 0 && present(rate);
  return <section className="report-dashboard">
    <div className="report-heading"><div><Typography.Title level={3}>Tổng hợp điều phối và SLA</Typography.Title><p className="muted">Nhìn nhanh tình hình tiếp nhận, phân công và hạn xử lý.</p></div>
      <Button icon={<Icon name="refresh" size={16} />} onClick={() => void query.refresh()} loading={query.loading}>Tải lại báo cáo</Button></div>
    <p className="report-source-note">Dữ liệu ứng dụng demo, không phải kết quả thực nghiệm hoặc hiệu quả vận hành doanh nghiệp. Các nhóm chỉ số dùng cửa sổ và mẫu số riêng.</p>
    {query.error != null && <Alert type="error" showIcon message={errorText(query.error)} description={d ? 'Số liệu dưới đây từ lần tải thành công trước; hãy tải lại để xác nhận hiện trạng.' : undefined} />}
    {query.loading && !d && <Skeleton active paragraph={{ rows: 6 }} />}
    {d && s && <>
      <div className="report-stats">
        <Stat icon="ticket" label="Yêu cầu được tạo" value={number(d.creation_cohort.ticket_count)} note="Ticket tạo trong cửa sổ báo cáo" />
        <Stat icon="check" label="Tỷ lệ đã phân công" value={percent(rate)} note={`${number(d.creation_cohort.assigned_ticket_count)} / ${number(d.creation_cohort.ticket_count)} ticket có phân công đã lưu`} />
        <Stat icon="clock" label="Yêu cầu đến hạn" value={number(s.due_cohort.ticket_count)} note="Nhóm ticket đến hạn trong cửa sổ SLA" />
        <Stat icon="chart" label="Tỷ lệ trễ hạn" value={percent(s.due_cohort.missed_deadline_rate)} note={`${number(s.due_cohort.missed_deadline_count)} / ${number(s.due_cohort.ticket_count)} ticket đến hạn`} />
      </div>
      <div className="report-chart-grid">
        <figure className="report-chart"><figcaption><h4>Tình hình phân công</h4><p>Chỉ tính ticket được tạo trong cửa sổ báo cáo.</p></figcaption>
          <div className="report-donut-layout"><div className={`report-donut ${hasAssignmentSample ? '' : 'report-donut-empty'}`} style={hasAssignmentSample ? { background: `conic-gradient(var(--ui-brand) ${Math.max(0, Math.min(1, rate!)) * 360}deg, #e5ebf3 0deg)` } : undefined} aria-hidden="true"><span>{hasAssignmentSample ? percent(rate) : '—'}</span></div>
          <div className="report-legend"><b>{hasAssignmentSample ? `${number(d.creation_cohort.assigned_ticket_count)} / ${number(d.creation_cohort.ticket_count)} ticket đã được giao` : 'Chưa có mẫu'}</b>
            <p><i className="legend-dot blue" />Đã có phân công: <strong>{number(d.creation_cohort.assigned_ticket_count)}</strong></p>
            <p><i className="legend-dot neutral" />Chưa có phân công: <strong>{number(d.creation_cohort.unassigned_ticket_count)}</strong></p></div></div>
          <p className="report-chart-foot">Đang chờ nguồn lực: <b>{number(d.creation_cohort.queued_ticket_count)}</b>. Chờ nguồn lực là một phần của nhóm chưa giao, không cộng thành nhóm thứ ba.</p>
        </figure>
        <Bars title="Cách thức phân công" note="Lượt phân công có thể nhiều hơn số ticket do giao lại. AUTO có run COMMITTED là một phần của AUTO, không cộng thêm vào tổng." rows={[
          { label: 'Tự động · AUTO', value: d.assignment_records.auto },
          { label: 'Thủ công · MANUAL', value: d.assignment_records.manual, tone: 'teal' },
          { label: 'AUTO có run COMMITTED', value: d.assignment_records.auto_committed, tone: 'violet' },
        ]} />
        <Bars title="Kết quả xử lý theo hạn" note={`Mẫu số: ${number(s.due_cohort.ticket_count)} ticket đến hạn. Bao gồm ticket review, chờ nguồn lực và chưa giao.`} scale={s.due_cohort.ticket_count} rows={[
          { label: 'Hoàn tất đúng hạn', value: s.due_cohort.completed_on_time_count, tone: 'teal' },
          { label: 'Hoàn tất trễ hạn', value: s.due_cohort.completed_late_count, tone: 'red' },
          { label: 'Đến hạn còn nhu cầu xử lý', value: s.due_cohort.current_demand_count, tone: 'amber' },
        ]} />
        <Bars title="Cảnh báo tại thời điểm hiện tại" note="Snapshot nhu cầu đang mở, khác nhóm đến hạn ở biểu đồ bên cạnh. Risk là ước lượng, không phải số ticket trễ thực tế." rows={[
          { label: 'Gần hạn xử lý', value: s.current_snapshot.near_deadline_count, tone: 'amber' },
          { label: 'Đã quá hạn', value: s.current_snapshot.breached_count, tone: 'red' },
          { label: 'Risk ước lượng đang mở', value: s.risk_proxy.open_risk_proxy_ticket_count, tone: 'violet' },
        ]} />
        <Bars title="Trạng thái lượt điều phối" note="Đếm run được tạo trong cửa sổ báo cáo; COMMITTED xác nhận kết quả đã được lưu." rows={Object.entries(d.run_creation_cohort).map(([label, value]) => ({ label, value }))} />
        <Bars title="Kết quả solver" note="Đếm theo nhóm run. OPTIMAL/FEASIBLE là trạng thái giải, không tự xác nhận đã lưu phân công." rows={Object.entries(d.run_solver_statuses).map(([label, value]) => ({ label, value, tone: 'teal' }))} />
      </div>
      <Collapse className="report-details" items={[
        { key: 'metrics', label: 'Xem bảng số liệu đầy đủ', children: <Table rowKey="label" pagination={false} dataSource={metrics} columns={[{ title: 'Chỉ số và nhóm đo', dataIndex: 'label' }, { title: 'Giá trị', dataIndex: 'value' }]} /> },
        { key: 'context', label: 'Thời gian, nguồn dữ liệu và cách đọc', children: <><Descriptions column={1} size="small" items={[
          { key: 'dispatch', label: 'Snapshot điều phối (UTC)', children: utc(d.as_of) },
          { key: 'sla', label: 'Snapshot SLA (UTC)', children: utc(s.as_of) },
          { key: 'dispatch-window', label: 'Cửa sổ tạo ticket / run', children: `(${utc(d.window_start)}, ${utc(d.window_end)}]` },
          { key: 'sla-window', label: 'Cửa sổ đến hạn SLA', children: `(${utc(s.window_start)}, ${utc(s.window_end)}]` },
          { key: 'source', label: 'Nguồn đo', children: d.measurement_source },
        ]} /><p className="muted">Cửa sổ (bắt đầu, kết thúc]. Nhóm ticket tạo mới, nhóm đến hạn và nhóm run khác nhau. Lượt phân công có thể nhiều hơn số ticket do giao lại. Pending reopen vẫn thuộc nhu cầu hiện tại. Chưa có mẫu khác với giá trị 0.</p></> },
      ]} />
    </>}
  </section>;
}

