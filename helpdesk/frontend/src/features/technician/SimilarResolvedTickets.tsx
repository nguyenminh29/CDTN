import { useCallback } from 'react';
import { Alert, Button, Card, Collapse, Empty, Spin } from 'antd';
import { ApiClient, errorText, usePolling } from '../../shared/api/client';
import { timestamp, type Ticket } from '../requester/contracts';

type Reference = Pick<Ticket, 'id' | 'code' | 'title' | 'description' | 'solution' | 'resolved_at'>;
export default function SimilarResolvedTickets({ client, id, revision }: { client: ApiClient; id: number; revision: number }) {
  const load = useCallback((signal: AbortSignal) => client.request<{ items: Reference[]; keywords: string[] }>(
    `/api/v1/tickets/${id}/similar-resolved`, { signal }), [client, id, revision]);
  const query = usePolling(load);
  return <Card title="Ticket tương tự đã xử lý" extra={<Button onClick={() => void query.refresh()}>Tải lại gợi ý</Button>}>
    <p>Gợi ý theo từ khóa trong tiêu đề và mô tả, chỉ để tham khảo. Cùng biểu hiện có thể khác nguyên nhân; hãy kiểm tra trước khi áp dụng cách sửa.</p>
    {query.error != null ? <Alert type="error" message={errorText(query.error)} /> : query.loading && !query.data ? <Spin /> :
      !query.data?.items.length ? <Empty description="Chưa tìm thấy ticket đã xử lý có từ khóa phù hợp." /> :
        <Collapse items={query.data.items.map(ticket => ({ key: ticket.id, label: `${ticket.code} · ${ticket.title}`,
          children: <><p>Đã xử lý: {timestamp(ticket.resolved_at)}</p><p className="preserve-text">{ticket.description}</p>
            <b>Cách xử lý đã ghi</b><p className="preserve-text">{ticket.solution}</p></> }))} />}
  </Card>;
}
