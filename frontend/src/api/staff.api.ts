import {apiRequest} from './client';
export interface StaffJob {id:string;title:string;status:string;location:string;employment_type:string;work_mode:string;description:string;required_skills:string[];experience_min_years:number;experience_max_years:number|null;salary_lpa_min:number|null;salary_lpa_max:number|null}
export interface Jobs {jobs:StaffJob[];total:number}
export interface Application {id:string;job_title:string;status:string;submitted_at:string}
export interface Applications {applications:Application[];total:number}
export interface Company {organization_id:string;name:string;website:string|null;description:string}
export interface Invitation {invitation_id:string;email:string;status:string;expires_at:string}
export interface PendingCompany {organization_id:string;name:string;admin_name:string;admin_email:string;status:string}
export interface Model {key:string;model_id:string;kind:string;loaded:boolean}
export interface Audit {id:string;event:string;occurred_at:string}
export interface Ticket {ticket_id:string;subject:string;message:string;status:string;reply:string|null}
export const org=(tenant:string)=>'/organizations/'+encodeURIComponent(tenant);
export const staffApi={
 jobs:(t:string,id:string,offset=0)=>apiRequest<Jobs>(org(id)+'/jobs?limit=20&offset='+offset,t),
 applications:(t:string,id:string,offset=0)=>apiRequest<Applications>(org(id)+'/applications?limit=20&offset='+offset,t),
 company:(t:string,id:string)=>apiRequest<Company>(org(id)+'/profile',t),
 invitations:(t:string,id:string)=>apiRequest<Invitation[]>(org(id)+'/hr/invitations',t),
 pending:(t:string)=>apiRequest<PendingCompany[]>('/platform/organizations/pending',t),
 models:(t:string)=>apiRequest<Model[]>('/platform/inference/models',t),
 audit:(t:string,offset=0)=>apiRequest<Audit[]>('/platform/security/audit?limit=50&offset='+offset,t),
 tickets:(t:string,id:string|null,escalated=false)=>apiRequest<Ticket[]>((id?org(id):'/platform')+'/support/tickets'+(escalated?'/escalated':''),t),
 mutate:(t:string,path:string,method:'POST'|'PATCH',body?:object)=>apiRequest<unknown>(path,t,{method,...(body?{body:JSON.stringify(body)}:{})})
};
