import {apiRequest} from './client';
import {org} from './staff.api';
import type {Application} from './candidate.api';
export type ApplicationStatus='submitted'|'under_review'|'shortlisted'|'rejected';
export const transitions:Record<ApplicationStatus,ApplicationStatus[]>={submitted:['under_review','rejected'],under_review:['shortlisted','rejected'],shortlisted:['rejected'],rejected:[]};
export function applicationReviewApi(token:string,tenant:string){
 const root=org(tenant)+'/applications';
 return {
 list:(offset:number,status:string,job:string)=>{const q=new URLSearchParams({limit:'20',offset:String(offset)});if(status)q.set('status',status);if(job)q.set('job_id',job);return apiRequest<{applications:Application[];total:number}>(root+'?'+q,token)},
 get:(id:string)=>apiRequest<Application>(root+'/'+encodeURIComponent(id),token),
 update:(id:string,status:ApplicationStatus,reason:string)=>apiRequest<Application>(root+'/'+encodeURIComponent(id)+'/status',token,{method:'PATCH',body:JSON.stringify({status,reason:reason||null})})
 };
}
