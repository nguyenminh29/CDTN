export type Health = {
  status: 'ok' | 'unavailable';
  scope: 'api_database';
  components: { api: string; database: string; worker: string; model: string; policy: string };
};

const baseUrl = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

export async function getHealth(signal: AbortSignal): Promise<Health> {
  const response = await fetch(`${baseUrl}/health/ready`, {
    signal, headers: { Accept: 'application/json' }, cache: 'no-store',
  });
  const body: Health = await response.json();
  if (!response.ok || body.status !== 'ok' || body.scope !== 'api_database'
      || body.components?.api !== 'up' || body.components?.database !== 'up') {
    throw new Error('System unavailable');
  }
  return body;
}

import type { ApiClient } from './shared/api/client';
import type { Comment, Notification, Page, Ticket } from './features/requester/contracts';

export const loadTickets = (client: ApiClient, page: number, signal: AbortSignal) =>
  client.request<Page<Ticket>>(`/api/v1/tickets?mine=true&page=${page}&page_size=10`, { signal });
export const loadTicket = (client: ApiClient, id: number, signal: AbortSignal) =>
  client.request<Ticket>(`/api/v1/tickets/${id}`, { signal });
export const loadComments = (client: ApiClient, id: number, page: number, signal: AbortSignal) =>
  client.request<Page<Comment>>(`/api/v1/tickets/${id}/comments?page=${page}&page_size=10`, { signal });
export const loadNotifications = (client: ApiClient, page: number, signal: AbortSignal) =>
  client.request<Page<Notification>>(`/api/v1/notifications?page=${page}&page_size=10`, { signal });

import type { Workload } from './features/technician/contracts';

export const loadAssignedTickets = (client: ApiClient, page: number, signal: AbortSignal) =>
  client.request<Page<Ticket>>(`/api/v1/tickets?assigned=true&page=${page}&page_size=10`, { signal });
export const loadOwnWorkload = (client: ApiClient, signal: AbortSignal) =>
  client.request<{ items: Workload[] }>('/api/v1/technicians/workload', { signal });

import type { AuditEvent, CandidatePage, ReviewPage, SupervisorWorkload } from './features/supervisor/contracts';
export const loadReviewCases = (client: ApiClient, page: number, signal: AbortSignal, status = '', ticketId?: number) =>
  client.request<ReviewPage>(`/api/v1/supervisor/review-cases?page=${page}&page_size=10${status ? `&status=${status}` : ''}${ticketId ? `&ticket_id=${ticketId}` : ''}`, { signal });
export const loadCandidates = (client: ApiClient, id: number, page: number, signal: AbortSignal) =>
  client.request<CandidatePage>(`/api/v1/tickets/${id}/candidates?page=${page}&page_size=10`, { signal });
export const loadSupervisorTickets = (client: ApiClient, page: number, signal: AbortSignal) =>
  client.request<Page<Ticket>>(`/api/v1/tickets?page=${page}&page_size=10`, { signal });
export const loadTicketEvents = (client: ApiClient, id: number, page: number, signal: AbortSignal) =>
  client.request<Page<AuditEvent>>(`/api/v1/tickets/${id}/events?page=${page}&page_size=10`, { signal });
export const loadSupervisorWorkload = (client: ApiClient, signal: AbortSignal) =>
  client.request<{ items: SupervisorWorkload[] }>('/api/v1/technicians/workload', { signal });
