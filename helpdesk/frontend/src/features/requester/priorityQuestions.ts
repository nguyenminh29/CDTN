import type { Level, TicketInput } from './contracts';

export type WorkStatus = Level | 'KEEP';
export type AffectedScope = 'SELF' | 'GROUP' | 'WIDESPREAD' | 'UNKNOWN' | 'KEEP';
export type PriorityAnswers = { workStatus: WorkStatus; affectedScope: AffectedScope };
export type TicketFormValues = Omit<TicketInput, 'impact' | 'urgency'> & PriorityAnswers & { reason?: string };

export const workOptions = [
  { value: 'LOW', label: 'Làm được bình thường' },
  { value: 'MEDIUM', label: 'Có cách làm tạm' },
  { value: 'HIGH', label: 'Đang bị gián đoạn hoàn toàn' },
];
export const scopeOptions = [
  { value: 'SELF', label: 'Chỉ biết trường hợp của tôi' },
  { value: 'GROUP', label: 'Có người khác đã xác nhận cùng gặp lỗi' },
  { value: 'WIDESPREAD', label: 'Nhiều người đã xác nhận / dịch vụ chung bị gián đoạn' },
  { value: 'UNKNOWN', label: 'Tôi chưa rõ ai khác bị' },
];
export const levelLabels: Record<Level, string> = { LOW: 'Thấp', MEDIUM: 'Trung bình', HIGH: 'Cao' };

export function priorityInput(answers: PriorityAnswers, saved?: Pick<TicketInput, 'impact' | 'urgency'>): Pick<TicketInput, 'impact' | 'urgency'> {
  const urgency = answers.workStatus === 'KEEP' ? saved?.urgency : answers.workStatus;
  if (!urgency || !['LOW', 'MEDIUM', 'HIGH'].includes(urgency)) throw new Error('Chọn hiện trạng công việc.');
  let impact: Level;
  switch (answers.affectedScope) {
    case 'SELF': impact = urgency === 'HIGH' ? 'MEDIUM' : 'LOW'; break;
    case 'GROUP':
    case 'UNKNOWN': impact = 'MEDIUM'; break;
    case 'WIDESPREAD': impact = 'HIGH'; break;
    case 'KEEP':
      if (!saved) throw new Error('Không có mức ảnh hưởng đã lưu.');
      impact = saved.impact; break;
    default: throw new Error('Chọn phạm vi bạn biết.');
  }
  return { impact, urgency };
}

export function ticketInput(values: TicketFormValues, saved?: Pick<TicketInput, 'impact' | 'urgency'>): TicketInput {
  return { title: values.title, description: values.description, ...priorityInput(values, saved),
    ...(values.intake_answers && (values.intake_answers.service || values.intake_answers.symptom)
      ? { intake_answers: values.intake_answers } : {}) };
}
