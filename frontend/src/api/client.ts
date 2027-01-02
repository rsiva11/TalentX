import { API_ROOT } from '../config/env';

export interface ApiEnvelope<T> { success: boolean; message: string; data: T }
export class ApiError extends Error {
  constructor(public readonly status: number, message: string) { super(message); this.name = 'ApiError'; }
}
export async function apiRequest<T>(path: string, accessToken: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set('Accept', 'application/json');
  if (accessToken) headers.set('Authorization', 'Bearer ' + accessToken);
  if (typeof options.body === 'string' && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  const response = await fetch(API_ROOT + path, { ...options, headers, cache: 'no-store', credentials: 'omit', redirect: 'error' });
  if (response.status === 204) return undefined as T;
  const payload = await response.json().catch(() => null) as ApiEnvelope<T> | null;
  if (!response.ok || !payload || payload.success !== true || !('data' in payload)) {
    throw new ApiError(response.status, response.status === 401 ? (path === '/auth/login' ? 'Invalid email or password.' : 'Please sign in again.') :
      response.status === 422 ? 'Check the information entered and try again.' :
      response.status === 429 ? 'Too many requests. Please try again later.' :
      response.status >= 500 ? 'Service temporarily unavailable.' :
      typeof payload?.message === 'string' ? payload.message : 'Unable to complete request.');
  }
  return payload.data;
}
export interface Session { access_token: string; refresh_token: string; expires_in: number }
export interface Education {institution:string;qualification:string;field_of_study:string;start_date:string;end_date:string;description:string}
export interface Experience {company:string;job_title:string;start_date:string;end_date:string;is_current:boolean;description:string}
export interface Profile { headline: string; summary: string; bio: string; location: string; open_to_work: boolean; skills: string[]; education?:Education[]; experience?:Experience[]; profile_picture_id?:string|null }
export async function candidateSession(email: string, password: string): Promise<Session> {
  const session = await apiRequest<Session>('/auth/login', '', { method: 'POST', body: JSON.stringify({ email, password }) });
  try {
    // A missing profile is allowed; the server still performs the candidate identity check.
    await apiRequest<Profile>('/candidates/profile', session.access_token).catch(e => {
      if (!(e instanceof ApiError && e.status === 404)) throw e;
    });
    return session;
  } catch (e) {
    await revokeSession(session).catch(() => undefined);
    throw e;
  }
}
export async function revokeSession(session: Session): Promise<void> {
  await apiRequest('/auth/logout', '', { method: 'POST', body: JSON.stringify({ refresh_token: session.refresh_token }) });
}
export async function candidateLogin(email: string, password: string): Promise<string> {
  return (await candidateSession(email, password)).access_token;
}
