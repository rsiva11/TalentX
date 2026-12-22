/** Minimal shared API wrapper; no credentials persisted to browser storage. */
const API_ROOT = '/api/v1';

export interface ApiEnvelope<T> {
  success: boolean;
  message: string;
  data: T;
}

export async function apiRequest<T>(
  path: string,
  accessToken: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(API_ROOT + path, {
    ...options,
    headers: {
      Accept: 'application/json',
      Authorization: 'Bearer ' + accessToken,
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...options.headers,
    },
  });
  const payload = await response.json().catch(() => null) as
    | ApiEnvelope<T>
    | { message?: string }
    | null;
  if (!response.ok || !payload || !('data' in payload)) {
    throw new Error(payload?.message || 'Unable to complete request');
  }
  return payload.data;
}

export async function candidateLogin(email: string, password: string): Promise<string> {
  const response = await fetch(API_ROOT + '/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  const result = await response.json().catch(() => null) as
    | { data?: { access_token?: string }; message?: string } | null;
  if (!response.ok || !result?.data?.access_token) {
    throw new Error(result?.message || 'Could not sign in');
  }
  const token = result.data.access_token;
  // Require a candidate account: avoid displaying recruiter screens on this shell.
  const user = await apiRequest<{ role?: string | null; memberships?: Array<{ role: string }> }>(
    '/auth/me', token,
  );
  if (user.role && user.role !== 'candidate') {
    throw new Error('This interview page is for candidate accounts only');
  }
  if (user.memberships?.some(m => m.role === 'recruiter' || m.role === 'organization_admin')) {
    throw new Error('This interview page is for candidate accounts only');
  }
  return token;
}
