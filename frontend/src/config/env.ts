const configured = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/+$/, '');
if (!(configured.startsWith('/') && !configured.startsWith('//')) && !/^https?:\/\//i.test(configured)) {
  throw new Error('Invalid VITE_API_BASE_URL');
}
export const API_ROOT = configured;
