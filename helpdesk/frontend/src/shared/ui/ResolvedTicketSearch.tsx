import { deviceServiceOptions } from '../config/deviceServices';
import { useCallback, useId, useState } from 'react';
import { Alert, Card, Empty, Input, List, Pagination, Typography, Select, Collapse } from 'antd';
import { ApiClient, errorText, usePolling } from '../api/client';
import { timestamp, type Page, type Ticket } from '../../features/requester/contracts';

type SearchResult = Pick<Ticket, 'id' | 'code' | 'title' | 'description' | 'solution' | 'ticket_status' | 'resolved_at'>;

export default function ResolvedTicketSearch({ client, teamHistory = false }: { client: ApiClient; teamHistory?: boolean }) {
  const suggestionId = useId();
  const [selectedService, setSelectedService] = useState<string>();
  const [text, setText] = useState('');
  const [search, setSearch] = useState<string>();
  const [page, setPage] = useState(1);
  const requestKey = JSON.stringify([search, selectedService, page, teamHistory]);
  const load = useCallback(async (signal: AbortSignal) => {
    if (search === undefined) return { items: [] as SearchResult[], total: 0, page: 1, page_size: 10, queryKey: requestKey };
    const params = new URLSearchParams({ q: search, resolved_only: 'true', page: String(page), page_size: '10' });
    if (selectedService) params.set('service', selectedService);
    const response = await client.request<Page<SearchResult>>(`${teamHistory ? '/api/v1/resolved-ticket-history' : '/api/v1/tickets'}?${params}`, { signal });
    return { ...response, queryKey: requestKey };
  }, [client, search, page, teamHistory, selectedService, requestKey]);
  const result = usePolling(load);
  const data = result.data?.queryKey === requestKey ? result.data : undefined;
  return <Card title="Tra cứu cách sửa">
    <p>Nhập từ khóa trong mã ticket, tiêu đề, mô tả hoặc cách sửa. {teamHistory ? 'Tra cứu chỉ đọc cách xử lý ticket đã hoàn tất của cả đội; không mở rộng quyền sửa hoặc xem trao đổi riêng.' : 'Chỉ hiển thị ticket đã xử lý có giải pháp và thuộc quyền xem của bạn.'}</p>
    <div style={{ marginBottom: 16 }}>
      <label htmlFor={suggestionId} style={{ display: 'block', marginBottom: 8 }}>Chọn thiết bị hoặc dịch vụ</label>
      <Select id={suggestionId} aria-label="Chọn thiết bị hoặc dịch vụ" placeholder="Chọn thiết bị hoặc dịch vụ cần tra cứu…"
        style={{ width: '100%' }} showSearch allowClear options={deviceServiceOptions.filter(option => option.value !== 'Tôi chưa rõ')} optionFilterProp="label"
        value={selectedService}
        onChange={(value: string | undefined) => {
          setSelectedService(value);
          setText(''); setSearch(value === undefined ? undefined : ''); setPage(1);
        }} />
    </div>
    {selectedService && <p className="muted">Đang lọc: {selectedService}. Từ khóa bên dưới chỉ tìm trong mục này.</p>}
    <Input.Search aria-label="Tìm cách xử lý ticket cũ" placeholder={selectedService ? "Nhập thêm từ khóa trong thiết bị/dịch vụ đã chọn…" : "Ví dụ: Wi-Fi, máy in, cài lại driver"} maxLength={200}
      value={text} onChange={event => { setText(event.target.value); }} enterButton="Tìm kiếm" allowClear
      onSearch={value => { setSearch(value.trim()); setPage(1); }} />
    {result.error != null && <Alert type="error" showIcon message={errorText(result.error)} />}
    {search !== undefined && <>
      <List loading={result.loading || (search !== undefined && !data && result.error == null)} dataSource={result.error ? [] : data?.items || []}
        locale={{ emptyText: <Empty description="Không có ticket đã xử lý phù hợp trong quyền xem của bạn." /> }}
        renderItem={ticket => <List.Item><div style={{ width: '100%' }}>
          <Typography.Title level={5}>{ticket.code} · {ticket.title}</Typography.Title>
          <p>{ticket.ticket_status === 'CLOSED' ? 'Đã đóng' : 'Đã xử lý, chờ xác nhận'} · {timestamp(ticket.resolved_at)}</p>
          <Typography.Paragraph ellipsis={{ rows: 2 }}>{ticket.solution}</Typography.Paragraph>
          <Collapse items={[{ key: String(ticket.id), label: 'Xem lỗi và cách xử lý đầy đủ', children: <>
            <b>Mô tả lỗi</b><Typography.Paragraph style={{ whiteSpace: 'pre-wrap' }}>{ticket.description}</Typography.Paragraph>
            <b>Cách xử lý đã ghi</b><Typography.Paragraph style={{ whiteSpace: 'pre-wrap' }}>{ticket.solution}</Typography.Paragraph>
          </> }]} />
        </div></List.Item>} />
      <Pagination current={page} pageSize={10} total={result.error ? 0 : data?.total || 0}
        showSizeChanger={false} onChange={setPage} showTotal={total => `${total} kết quả`} />
    </>}
  </Card>;
}
