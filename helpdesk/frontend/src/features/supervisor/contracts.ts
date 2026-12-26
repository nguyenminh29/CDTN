import type { Ticket } from '../requester/contracts';
import type { Workload } from '../technician/contracts';
import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError, type PendingAction } from '../../shared/api/client';
export type { Ticket, User, Page } from '../requester/contracts';
export { timestamp, timezoneLabel, priorityLabels } from '../requester/contracts';
export type Review = { id: number; ticket_id: number; input_revision: number; reason_code: string; blocker: boolean; status: string; code: string; title: string; ticket_status: string; dispatch_status: string; row_version: number; priority: string | null; due_at: string | null; created_at: string; requested_at: string | null; resolved_at: string | null };
export type ReviewPage = { items: Review[]; total: number; page: number; page_size: number; as_of: string; dispatch_version: number };
export type Candidate = Workload & { resource_version: number; account_active: boolean; technician_role: boolean; available: boolean;
  availability: { timezone: string; weekdays: number[]; start: string; end: string; leave_from: string | null; leave_to: string | null };
  skills: { code: string; level: number; verified_by: number; verified_at: string }[]; unknown_remaining: boolean;
  capacity_minutes: number; resource_eligible: boolean; eligible_for_auto: boolean; exclusion_reasons: string[] };
export type CandidatePage = { items: Candidate[]; total: number; page: number; page_size: number; as_of: string; dispatch_version: number;
  ticket: Pick<Ticket, 'id' | 'code' | 'title' | 'description' | 'ticket_status' | 'dispatch_status' | 'input_revision' | 'row_version' | 'impact' | 'urgency' | 'priority' | 'estimated_minutes' | 'remaining_minutes' | 'due_at'> & {
    category_code: string | null; information_source: string | null; validated_revision: number | null; validated_by: number | null; validated_at: string | null;
    required_skills: { skill_id: number; code: string; min_level: number; mandatory: boolean; importance: number; input_revision: number; active: boolean; source: string; evidence: string | null }[] };
  policy: { id: number; version: string; status: string; row_version: number; config_hash: string; horizon_minutes: number } | null;
  analysis: { id: number; input_revision: number; category: string; classification_score: number | null; margin: number | null; score_type: string; category_ranking: { code: string; score: number }[]; flags: string[]; review_reasons: string[] } | null;
  assignment: { id: number; technician_id: number; source: string; run_id: string | null; run_status: string | null; accepted_at: string | null; assigned_at: string } | null;
  gate_reasons: string[]; review_cases: { id: number; input_revision: number; reason_code: string; blocker: boolean; status: string; created_at: string }[];
  form_options: { categories: { id: number; code: string; name: string }[]; skills: { id: number; code: string; name: string }[] } };
export type AuditEvent = { id: number; type: string; source: string; reason: string | null; created_at: string; actor_id: number | null; before_after_json?: { before?: Record<string, unknown>; after?: Record<string, unknown> } };
export type SupervisorWorkload = Workload & { available: boolean; capacity_minutes: number; resource_version: number; eligible_for_new: boolean };
export type ResumeReopenDecision = { action: 'RESUME_REOPEN'; expected_version: number; remaining_minutes: number; reason: string };

export function useSupervisorCommand(client: ApiClient, id: number, refetch: () => Promise<unknown>) {
  const slot = `supervisor:ticket:${id}`;
  const [pending, setPending] = useState<PendingAction | undefined>(client.pending(slot));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const [reviewReady, setReviewReady] = useState(false);
  const running = useRef(false);
  const mounted = useRef(true);
  const controller = useRef(new AbortController());
  useEffect(() => {
    mounted.current = true; controller.current = new AbortController(); setPending(client.pending(slot));
    return () => { mounted.current = false; controller.current.abort(); };
  }, [client, slot]);
  const review = async () => { const result = await refetch(); if (mounted.current) setReviewReady(result !== undefined); };
  const acknowledge = () => { client.clear(slot); setPending(undefined); setError(undefined); setReviewReady(false); };
  const execute = async (name: string, payload: unknown): Promise<Record<string, unknown> | undefined> => {
    if (running.current || client.pending(slot)?.conflict) return;
    const action = client.prepare(slot, `/api/v1/tickets/${id}/${name}`, payload);
    running.current = true; setBusy(true); setPending({ ...action }); setError(undefined);
    try {
      const result = await client.send<Record<string, unknown>>(action, controller.current.signal);
      client.clear(slot);
      if (mounted.current) { setPending(undefined); return result; }
    } catch (failure) {
      if (!mounted.current) return;
      setError(failure);
      if (failure instanceof ApiError && [403, 404, 409].includes(failure.status)) {
        action.conflict = true; setPending({ ...action }); await review();
      } else if (failure instanceof ApiError && failure.status >= 400 && failure.status < 500) {
        client.clear(slot); setPending(undefined); await refetch();
      }
    } finally { running.current = false; if (mounted.current) setBusy(false); }
  };
  return { pending, busy, error, review, reviewReady, acknowledge, execute };
}
export type SupervisorCommand = ReturnType<typeof useSupervisorCommand>;
