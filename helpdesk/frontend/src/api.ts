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
