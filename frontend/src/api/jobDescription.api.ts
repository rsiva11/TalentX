import {apiRequest} from './client';
import {org} from './staff.api';
export interface JobDraft {title:string;description:string;location:string;employment_type:string;work_mode:string;required_skills:string[];experience_min_years:number;experience_max_years:number|null;salary_lpa_min:number|null;salary_lpa_max:number|null}
export interface JobPreview {draft:JobDraft;responsibilities:string[];preferred_skills:string[];suggested_qualifications:string[];notice:string}
export const generateJob=(token:string,tenant:string,body:object)=>apiRequest<JobPreview>(org(tenant)+'/jobs/generate-description',token,{method:'POST',body:JSON.stringify(body)});
export const saveJobDraft=(token:string,tenant:string,body:JobDraft)=>apiRequest<{id:string;status:string}>(org(tenant)+'/jobs',token,{method:'POST',body:JSON.stringify(body)});
