import {apiRequest} from './client';
import {org} from './staff.api';
export const jobStatuses=['draft','published','closed'] as const;
export const applicationStatuses=['submitted','under_review','shortlisted','rejected'] as const;
export async function recruitmentCounts(token:string,tenant:string){
 const root=org(tenant);
 const count=async(path:string)=>{const data=await apiRequest<{total:number}>(root+path,token);return data.total};
 const jobs=await Promise.all(jobStatuses.map(async status=>({status,total:await count('/jobs?limit=1&status='+status)})));
 const applications=await Promise.all(applicationStatuses.map(async status=>({status,total:await count('/applications?limit=1&status='+status)})));
 const [interviews,hiring]=await Promise.all([count('/interviews?limit=1'),count('/hiring/recommendations?limit=1')]);
 return {jobs,applications,interviews,hiring,observedAt:new Date().toISOString()};
}
