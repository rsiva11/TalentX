import { apiRequest } from './client';

export type InterviewStatus = 'invited' | 'checked_in' | 'completed' | 'missed';
export interface Interview {
  id: string;
  application_id: string;
  job_id: string;
  scheduled_at: string;
  sent_at: string;
  expires_at: string;
  status: InterviewStatus;
  meeting_url: string;
  instructions: string;
  checked_in_at: string | null;
  completed_at: string | null;
}

export interface InterviewList {
  interviews: Interview[];
  total: number;
  limit: number;
  offset: number;
}

export const interviewApi = {
  list: (token: string, offset = 0) =>
    apiRequest<InterviewList>('/interviews/me?limit=20&offset=' + offset, token),
  checkIn: (token: string, id: string) =>
    apiRequest<Interview>('/interviews/me/' + encodeURIComponent(id) + '/check-in', token, {
      method: 'POST',
    }),
};
