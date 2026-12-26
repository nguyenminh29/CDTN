import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import { ApiClient, ApiError } from '../../shared/api/client';
import type { User } from '../requester/contracts';

type Session = { user: User; client: ApiClient; generation: number };
type SessionContextValue = { session: Session | null; notice: string; authorityError: unknown;
  refreshUser: (signal?: AbortSignal) => Promise<User>; login: (email: string, password: string) => Promise<void>; logout: () => void };
const SessionContext = createContext<SessionContextValue | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [notice, setNotice] = useState('');
  const [authorityError, setAuthorityError] = useState<unknown>();
  const current = useRef<ApiClient | null>(null);
  const currentUser = useRef<User | null>(null);
  const accessToken = useRef('');
  const generation = useRef(0);
  const expiry = useRef<number | undefined>(undefined);
  const clear = (message = '') => {
    generation.current += 1;
    window.clearTimeout(expiry.current);
    current.current?.stop(); current.current = null;
    currentUser.current = null; accessToken.current = ''; setAuthorityError(undefined);
    setSession(null); setNotice(message);
  };
  const login = async (email: string, password: string) => {
    clear();
    const attempt = generation.current;
    const guest = new ApiClient();
    current.current = guest;
    try {
      const token = await guest.request<{ access_token: string; expires_in: number }>('/api/v1/auth/token', {
        method: 'POST', body: JSON.stringify({ email, password }),
      });
      if (attempt !== generation.current) return;
      guest.stop();
      const client = new ApiClient(token.access_token, () => {
        if (attempt === generation.current) clear('Phiên đã hết hạn hoặc tài khoản không còn hoạt động. Vui lòng đăng nhập lại.');
      });
      current.current = client;
      const user = await client.request<User>('/api/v1/users/me');
      if (!user.permissions.some(permission => ['ticket.read_own', 'ticket.read_assigned', 'dispatch.review', 'user.manage', 'taxonomy.manage', 'resource.manage', 'policy.read', 'policy.manage', 'report.read'].includes(permission))) throw new ApiError(403);
      if (attempt !== generation.current) return;
      accessToken.current = token.access_token; currentUser.current = user;
      expiry.current = window.setTimeout(() => clear('Phiên đã hết hạn. Vui lòng đăng nhập lại.'), token.expires_in * 1000);
      setSession({ user, client, generation: attempt });
    } catch (error) {
      if (attempt === generation.current) { current.current?.stop(); current.current = null; }
      throw error;
    }
  };
  const refreshUser = useCallback(async (signal?: AbortSignal) => {
    const client = current.current;
    if (!client || !currentUser.current) throw new DOMException('Session ended', 'AbortError');
    try {
      const user = await client.request<User>('/api/v1/users/me', { signal });
      if (signal?.aborted || current.current !== client) throw new DOMException('Session changed', 'AbortError');
      const signature = (value: User) => JSON.stringify([value.id, value.email, [...value.permissions].sort(), [...value.roles].sort()]);
      if (signature(user) !== signature(currentUser.current)) {
        // Revoke every in-flight request and old command snapshot when current
        // authority changes. The token stays only in this provider's memory.
        client.stop(); generation.current += 1;
        const replacement = new ApiClient(accessToken.current, () => clear('Phiên đã hết hạn hoặc tài khoản không còn hoạt động. Vui lòng đăng nhập lại.'));
        current.current = replacement; currentUser.current = user;
        setSession({ user, client: replacement, generation: generation.current });
      }
      setAuthorityError(undefined);
      return user;
    } catch (error) {
      if (!signal?.aborted && current.current === client) setAuthorityError(error);
      throw error;
    }
  }, []);
  useEffect(() => {
    if (!session) return;
    let timer: number | undefined;
    let controller: AbortController | undefined;
    let active = true;
    const poll = async () => {
      if (!active || document.hidden) return;
      controller = new AbortController();
      try { await refreshUser(controller.signal); } catch { /* UI gates Technician actions until authority is fresh. */ }
      if (active && !document.hidden) timer = window.setTimeout(poll, 5000);
    };
    const visibility = () => { window.clearTimeout(timer); controller?.abort(); if (!document.hidden) void poll(); };
    timer = window.setTimeout(poll, 5000);
    document.addEventListener('visibilitychange', visibility);
    return () => { active = false; window.clearTimeout(timer); controller?.abort(); document.removeEventListener('visibilitychange', visibility); };
  }, [session?.generation, refreshUser]);
  useEffect(() => () => { window.clearTimeout(expiry.current); current.current?.stop(); }, []);
  return <SessionContext.Provider value={{ session, notice, authorityError, refreshUser, login, logout: () => clear('Bạn đã đăng xuất.') }}>{children}</SessionContext.Provider>;
}
export function useSession() {
  const value = useContext(SessionContext);
  if (!value) throw new Error('SessionProvider required');
  return value;
}
