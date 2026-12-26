export type Level = 'LOW' | 'MEDIUM' | 'HIGH';
export type TicketInput = { title: string; description: string; impact: Level; urgency: Level; intake_answers?: { service: string; symptom: string } };
export type User = { id: number; email: string; roles: string[]; permissions: string[] };
export type Page<T> = { items: T[]; total: number; page: number; page_size: number };
export type Progress = {
  analysis_job: { status: string; input_revision: number; created_at: string; finished_at: string | null } | null;
  reviews: { id: number; kind: string; status: string; message: string; created_at: string; requested_at: string | null }[];
  pending_reopen: boolean;
  reopen_request: { review_case_id: number; reason: string; requested_at: string } | null;
  can_confirm_close: boolean;
};
export type Ticket = TicketInput & {
  intake_status?: { status: string; needs_clarification: boolean; reason?: string | null; task?: string | null; answers?: { service: string; symptom: string } | null };
  id: number; code: string; requester_id: number; input_revision: number; row_version: number;
  ticket_status: string; dispatch_status: string; priority: string | null;
  estimated_minutes: number | null; remaining_minutes: number | null;
  due_at: string | null; solution: string | null; created_at: string; updated_at: string;
  resolved_at: string | null; closed_at: string | null; requester_progress: Progress | null;
  assignment?: { id: number; technician_id: number; assigned_at: string; accepted_at: string | null } | null;
};
export type Comment = { id: number; body: string; created_at: string; visibility: string };
export type Notification = { id: number; ticket_id: number | null; kind: string; message: string; created_at: string; read_at: string | null };

export const timezone = 'Asia/Ho_Chi_Minh';
export const timezoneLabel = 'Asia/Ho_Chi_Minh · UTC+07:00';
export function timestamp(value: string | null | undefined) {
  return value ? new Intl.DateTimeFormat('vi-VN', { timeZone: timezone, day: '2-digit', month: '2-digit',
    year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false }).format(new Date(value)) : 'Chưa có';
}
export const ticketLabels: Record<string, string> = {
  OPEN: 'Đã tiếp nhận', ASSIGNED: 'Đã giao', IN_PROGRESS: 'Đang xử lý', WAITING_REQUESTER: 'Cần bạn bổ sung',
  RESOLVED: 'Chờ xác nhận kết quả', CLOSED: 'Đã đóng',
};
export const dispatchLabels: Record<string, string> = {
  PENDING_ANALYSIS: 'Chờ phân tích', ANALYZING: 'Đang phân tích', REVIEW_REQUIRED: 'IT đang xem xét',
  READY: 'Chờ điều phối', QUEUED: 'Chờ nguồn lực', ASSIGNED: 'Đã phân công', FINISHED: 'Hoàn tất',
};
export const jobLabels: Record<string, string> = { PENDING: 'Đang chờ', RUNNING: 'Đang phân tích',
  RETRY: 'Đang chờ thử lại', FAILED: 'IT cần kiểm tra tiến trình', DONE: 'Đã phân tích' };
export const priorityLabels: Record<string, string> = { P1_CRITICAL: 'P1 · Khẩn cấp', P2_HIGH: 'P2 · Cao', P3_MEDIUM: 'P3 · Trung bình', P4_LOW: 'P4 · Thấp' };
