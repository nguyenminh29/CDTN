import { Space, Tag } from 'antd';

const tickets: Record<string, string> = { OPEN: 'Đã tiếp nhận', ASSIGNED: 'Đã giao', IN_PROGRESS: 'Đang xử lý', WAITING_REQUESTER: 'Cần bạn bổ sung', RESOLVED: 'Chờ xác nhận kết quả', CLOSED: 'Đã đóng' };
const dispatch: Record<string, string> = { PENDING_ANALYSIS: 'Chờ phân tích', ANALYZING: 'Đang phân tích', REVIEW_REQUIRED: 'IT đang xem xét', READY: 'Chờ điều phối', QUEUED: 'Chờ nguồn lực', ASSIGNED: 'Đã phân công', FINISHED: 'Hoàn tất' };
const reviews: Record<string, string> = { OPEN: 'Mới mở', IN_REVIEW: 'Đang xem xét', RESOLVED: 'Đã xử lý' };

export default function TicketStatus({ ticketStatus, dispatchStatus, reviewStatus, pendingReopen = false, perspective = 'requester' }: {
  ticketStatus?: string; dispatchStatus?: string; reviewStatus?: string; pendingReopen?: boolean; perspective?: 'requester' | 'technician' | 'supervisor';
}) {
  let label = ticketStatus ? tickets[ticketStatus] || ticketStatus : '';
  if (perspective !== 'requester' && ticketStatus === 'WAITING_REQUESTER') label = 'Chờ requester bổ sung';
  if (perspective !== 'requester' && ticketStatus === 'RESOLVED') label = 'Đã giải quyết · Chờ xác nhận';
  return <Space className="ticket-status" direction="vertical" size={6}>
    {ticketStatus && <Tag aria-label="Trạng thái ticket" data-status-dimension="ticket" color={pendingReopen || ticketStatus === 'WAITING_REQUESTER' ? 'orange' : ticketStatus === 'CLOSED' ? 'green' : 'blue'}>{pendingReopen ? 'Chờ xử lý lại' : label}</Tag>}
    {dispatchStatus && <Tag aria-label="Trạng thái điều phối" data-status-dimension="dispatch">{dispatch[dispatchStatus] || dispatchStatus}</Tag>}
    {reviewStatus && <Tag aria-label="Trạng thái review" data-status-dimension="review" color={reviewStatus === 'RESOLVED' ? 'green' : 'orange'}>Review · {reviews[reviewStatus] || reviewStatus}</Tag>}
  </Space>;
}
