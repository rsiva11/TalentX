import { apiRequest } from './client';
export interface Job { id:string; organization_id:string; company_name:string; title:string; description:string; location:string; employment_type:string; work_mode:string; required_skills:string[]; experience_min_years:number; experience_max_years:number|null; published_at:string }
export interface JobPage { jobs:Job[]; total:number; offset:number; limit:number }
export interface Filters { q:string; location:string; employment_type:string; work_mode:string; experience_years:string; skill:string }
export const emptyFilters: Filters = {q:'',location:'',employment_type:'',work_mode:'',experience_years:'',skill:''};
export function searchJobs(token:string, filters:Filters, offset:number, signal:AbortSignal) {
  const query = new URLSearchParams({limit:'12',offset:String(offset)});
  for (const [key,value] of Object.entries(filters)) if (value.trim()) query.set(key,value.trim());
  return apiRequest<JobPage>('/jobs?'+query,token,{signal});
}
