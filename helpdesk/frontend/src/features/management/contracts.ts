import { useState } from 'react';
import { ApiClient, ApiError, useAction } from '../../shared/api/client';
import { useSession } from '../auth/session';

export type Page<T> = { items: T[]; total: number; page: number; page_size: number; create_state_hash: string };
export type Account = { id: number; email: string; display_name: string; is_active: boolean; roles: string[]; state_hash: string };
export type Catalog = { id: number; code: string; name: string; is_active: boolean; state_hash: string };
export type Resource = { technician_id: number; user_id: number; email: string; display_name: string; account_active: boolean;
  technician_role: boolean; resource_version: number; available: boolean; max_active: number; capacity_minutes: number;
  availability: { timezone: string; weekdays: number[]; start: string; end: string; leave_from: string | null; leave_to: string | null };
  skills: { skill_id: number; level: number; verified_by: number; verified_at: string }[] };
export type Configuration = { items: Resource[]; skills: Catalog[]; department_id: number };
export type Policy = { id: number; version: string; status: string; row_version: number; config_json: Record<string, unknown> };
export const managementPermissions = ['user.manage', 'taxonomy.manage', 'resource.manage', 'policy.read', 'policy.manage', 'report.read'];
export const roleNames: Record<string, string> = { REQUESTER: 'Người yêu cầu', TECHNICIAN: 'Kỹ thuật viên', SUPERVISOR: 'Điều phối viên', IT_MANAGER: 'Quản lý IT', SYSTEM_ADMINISTRATOR: 'Quản trị hệ thống' };

export function useManagementAction(client: ApiClient, slot: string, permission: string, refresh: () => Promise<unknown>) {
  const action = useAction(client, slot, refresh);
  const { refreshUser } = useSession();
  const [authorityError, setAuthorityError] = useState<unknown>();
  const execute = async (path: string, payload: unknown, method = 'POST') => {
    try {
      const user = await refreshUser();
      if (!user.permissions.includes(permission)) throw new ApiError(403);
      setAuthorityError(undefined);
      return await action.execute(path, payload, method);
    } catch (error) { setAuthorityError(error); return undefined; }
  };
  return { ...action, error: authorityError || action.error, execute };
}
