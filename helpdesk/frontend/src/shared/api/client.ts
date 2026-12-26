import { useCallback, useEffect, useRef, useState } from 'react';

// The existing dev proxy serves health only. API calls use the configured API
// origin (loopback by default); CORS is enforced by the backend.
const baseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
export class ApiError extends Error {
  constructor(public status: number, public code = '') { super(code); }
}
export function errorText(error: unknown): string {
  if (!(error instanceof ApiError)) return 'Mất kết nối hoặc hết thời gian chờ. Vui lòng thử lại.';
  const codes: Record<string, string> = {
    MANUAL_VALIDATION_REQUIRED: 'Supervisor cần xác thực thông tin hiện có trước khi tiếp tục xử lý lại hoặc giao thủ công.',
    PENDING_REOPEN: 'Yêu cầu đang chờ xử lý lại; cần Supervisor giải quyết trước khi xác nhận đóng.',
    INVALID_TICKET_TRANSITION: 'Thao tác này không phù hợp với trạng thái hiện tại của ticket. Hãy tải lại để kiểm tra.',

    CATALOG_PINNED: 'Danh mục đang được bộ phân tích tham chiếu; chưa thể ngừng hoạt động.',
    CATALOG_INCOMPATIBLE: 'Danh mục này chưa tương thích với bộ phân tích hiện hành. Hãy giữ ngừng hoạt động.',
    CATALOG_ID_CODE_RESERVED: 'ID hoặc code đã được dành cho danh mục hiện hành.',
    CATALOG_REFERENCED_BY_POLICY: 'Danh mục đang được policy nháp hoặc policy hoạt động tham chiếu.',
    USER_ALREADY_EXISTS: 'Email tài khoản đã tồn tại. Hãy tải lại và chọn tài khoản đó.',
    CATALOG_ALREADY_EXISTS: 'ID hoặc code danh mục đã tồn tại. Hãy tải lại danh mục.',
    CANNOT_SELF_VERIFY: 'Bạn không thể tự xác nhận skill của chính mình.',
  };
  if (codes[error.code]) return codes[error.code];
  const messages: Record<number, string> = {
    401: 'Phiên đăng nhập không hợp lệ hoặc đã hết hạn. Vui lòng đăng nhập lại.',
    403: 'Bạn không có quyền thực hiện thao tác này.', 404: 'Không tìm thấy yêu cầu trong phạm vi của bạn.',
    409: 'Hiện trạng đã thay đổi. Dữ liệu đang được tải lại; hãy xem lại trước thao tác mới.',
    422: 'Thông tin chưa hợp lệ. Hãy kiểm tra các trường và thử lại.', 503: 'Hệ thống tạm thời chưa sẵn sàng. Vui lòng thử lại.',
  };
  return messages[error.status] || 'Chưa thực hiện được thao tác. Vui lòng thử lại sau.';
}
export type PendingAction = { key: string; path: string; body: string; method: string; conflict?: boolean };

export class ApiClient {
  private controllers = new Set<AbortController>();
  private actions = new Map<string, PendingAction>();
  private stopped = false;
  constructor(private token = '', private onUnauthorized: () => void = () => {}) {}
  stop() {
    this.stopped = true;
    this.token = '';
    this.controllers.forEach(controller => controller.abort());
    this.controllers.clear();
    this.actions.clear();
  }
  pending(slot: string) { return this.actions.get(slot); }
  clear(slot: string) { this.actions.delete(slot); }
  prepare(slot: string, path: string, payload: unknown, method = 'POST'): PendingAction {
    const previous = this.actions.get(slot);
    if (previous) return previous;
    const action = { key: crypto.randomUUID(), path, body: JSON.stringify(payload), method };
    this.actions.set(slot, action);
    return action;
  }
  async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    if (this.stopped) throw new DOMException('Session ended', 'AbortError');
    const controller = new AbortController();
    const abort = () => controller.abort();
    options.signal?.addEventListener('abort', abort, { once: true });
    if (options.signal?.aborted) controller.abort();
    this.controllers.add(controller);
    const timer = window.setTimeout(abort, 12000);
    try {
      const response = await fetch(baseUrl + path, { ...options, signal: controller.signal, cache: 'no-store',
        headers: { Accept: 'application/json', ...(this.token ? { Authorization: `Bearer ${this.token}` } : {}),
          ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...options.headers } });
      if (response.status === 401) this.onUnauthorized();
      const body = await response.json().catch(() => null);
      if (!response.ok) throw new ApiError(response.status, body?.error?.code || '');
      return body as T;
    } finally {
      window.clearTimeout(timer);
      options.signal?.removeEventListener('abort', abort);
      this.controllers.delete(controller);
    }
  }
  send<T>(action: PendingAction, signal: AbortSignal) {
    return this.request<T>(action.path, { method: action.method, body: action.body, signal,
      headers: { 'Idempotency-Key': action.key } });
  }
}

// One in-flight read, only on a visible, mounted screen. Refresh cancels older reads.
export function usePolling<T>(load: (signal: AbortSignal) => Promise<T>) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<unknown>();
  const [loading, setLoading] = useState(true);
  const active = useRef(false);
  const current = useRef<AbortController | undefined>(undefined);
  const refresh = useCallback(async () => {
    current.current?.abort();
    const controller = new AbortController();
    current.current = controller;
    if (active.current) setLoading(true);
    try {
      const value = await load(controller.signal);
      if (active.current && !controller.signal.aborted) { setData(value); setError(undefined); return value; }
    } catch (failure) {
      if (active.current && !controller.signal.aborted) setError(failure);
    } finally {
      if (active.current && !controller.signal.aborted) setLoading(false);
    }
    return undefined;
  }, [load]);
  useEffect(() => {
    active.current = true;
    let timer: number | undefined;
    const poll = async () => {
      if (document.hidden || !active.current) return;
      await refresh();
      if (active.current && !document.hidden) timer = window.setTimeout(poll, 5000);
    };
    const visibility = () => {
      window.clearTimeout(timer);
      current.current?.abort();
      if (!document.hidden) void poll();
    };
    void poll();
    document.addEventListener('visibilitychange', visibility);
    return () => {
      active.current = false;
      window.clearTimeout(timer);
      current.current?.abort();
      document.removeEventListener('visibilitychange', visibility);
    };
  }, [refresh]);
  return { data, loading, error, refresh };
}

// Session-owned snapshots survive screen navigation after a network failure.
// A 409 requires refetched state and explicit review before a new action.
export function useAction(client: ApiClient, slot: string, refetch: () => Promise<unknown>) {
  const [pending, setPending] = useState(client.pending(slot));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const [reviewReady, setReviewReady] = useState(false);
  const controller = useRef(new AbortController());
  const mounted = useRef(true);
  useEffect(() => () => { mounted.current = false; controller.current.abort(); }, []);
  const review = async () => { const value = await refetch(); if (mounted.current) setReviewReady(value !== undefined); };
  const acknowledge = () => { client.clear(slot); setPending(undefined); setError(undefined); setReviewReady(false); };
  const execute = async <T,>(path: string, payload: unknown, method = 'POST'): Promise<T | undefined> => {
    if (busy || client.pending(slot)?.conflict) return undefined;
    const action = client.prepare(slot, path, payload, method);
    setPending(action); setBusy(true); setError(undefined);
    try {
      const result = await client.send<T>(action, controller.current.signal);
      client.clear(slot);
      if (mounted.current) setPending(undefined);
      return result;
    } catch (failure) {
      if (!mounted.current) return undefined;
      setError(failure);
      if (failure instanceof ApiError && failure.status === 409) {
        action.conflict = true;
        setPending({ ...action });
        await review();
      } else if (failure instanceof ApiError && failure.status >= 400 && failure.status < 500) {
        client.clear(slot); setPending(undefined);
      }
      return undefined;
    } finally { if (mounted.current) setBusy(false); }
  };
  return { pending, busy, error, execute, review, reviewReady, acknowledge };
}
