import { apiRequest } from './client';
export const registerCandidate = (email: string, full_name: string, password: string) =>
  apiRequest<{status: string; message: string}>('/candidates/register', '', {method:'POST', body: JSON.stringify({email, full_name, password})});
export const verifyCandidate = (email: string, otp: string) =>
  apiRequest<{status: string; message: string}>('/candidates/verify-email', '', {method:'POST', body: JSON.stringify({email, otp})});
