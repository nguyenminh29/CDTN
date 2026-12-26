import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError, type PendingAction } from '../../shared/api/client';
export { priorityLabels, timestamp, timezoneLabel } from '../requester/contracts';
export type { Ticket, User } from '../requester/contracts';

export type Workload = { technician_id: number; user_id: number; workload_minutes: number;
  horizon_minutes: number; residual_minutes: number; active_count: number; max_active: number;
  slots: number; overloaded: boolean; warnings: string[] };
export type CommandResult = { id: number; ticket_status: string; row_version: number; warnings: string[] };
export const technicianLabels: Record<string, string> = { OPEN: 'Chưa giao', ASSIGNED: 'Đã giao',
  IN_PROGRESS: 'Đang xử lý', WAITING_REQUESTER: 'Chờ requester bổ sung', RESOLVED: 'Đã giải quyết · Chờ xác nhận', CLOSED: 'Đã đóng' };
export type TechnicianAction = PendingAction & { assignmentId?: number };

// One session-owned slot per ticket serializes all lifecycle actions. The same
// ApiClient snapshot survives navigation; owner identity is pinned separately
// from expected_version so a lost successful response can still be replayed.
export function useTechnicianCommand(client: ApiClient, id: number, assignmentId: number | undefined,
  refetch: () => Promise<unknown>) {
  const slot = `technician:ticket:${id}`;
  const [pending, setPending] = useState<TechnicianAction | undefined>(client.pending(slot));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const [reviewReady, setReviewReady] = useState(false);
  const running = useRef(false);
  const mounted = useRef(true);
  const controller = useRef(new AbortController());
  useEffect(() => () => { mounted.current = false; controller.current.abort(); }, []);
  useEffect(() => {
    const action = client.pending(slot) as TechnicianAction | undefined;
    if (assignmentId !== undefined && action && action.assignmentId !== assignmentId && !action.conflict) {
      action.conflict = true; setPending({ ...action }); setReviewReady(false);
      setError(new ApiError(409, 'OWNER_CHANGED'));
    }
  }, [assignmentId, client, slot]);
  const review = async () => { const result = await refetch(); if (mounted.current) setReviewReady(result !== undefined); };
  const acknowledge = () => { client.clear(slot); setPending(undefined); setError(undefined); setReviewReady(false); };
  const execute = async (actionName: string, payload: unknown): Promise<CommandResult | undefined> => {
    if (running.current || client.pending(slot)?.conflict) return;
    const action = client.prepare(slot, `/api/v1/tickets/${id}/${actionName}`, payload) as TechnicianAction;
    if (action.assignmentId === undefined) action.assignmentId = assignmentId;
    running.current = true; setBusy(true); setPending({ ...action }); setError(undefined);
    try {
      const result = await client.send<CommandResult>(action, controller.current.signal);
      client.clear(slot);
      if (mounted.current) setPending(undefined);
      return mounted.current ? result : undefined;
    } catch (failure) {
      if (!mounted.current) return;
      setError(failure);
      if (failure instanceof ApiError && [403, 404, 409].includes(failure.status)) {
        action.conflict = true; setPending({ ...action }); await review();
      } else if (failure instanceof ApiError && failure.status >= 400 && failure.status < 500) {
        client.clear(slot); setPending(undefined); await refetch();
      }
      return;
    } finally { running.current = false; if (mounted.current) setBusy(false); }
  };
  return { pending, busy, error, review, reviewReady, acknowledge, execute };
}
