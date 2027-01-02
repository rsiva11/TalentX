import {apiRequest} from './client';
export interface CompanyEntry {id:string;name:string;status:string;admin_email:string;website:string|null}
export interface UserEntry {id:string;email:string;full_name:string;account_type:string|null;platform_role:string|null;is_active:boolean;email_verified:boolean}
export function directoryPage(token:string,kind:'companies'|'users',q:string,filter:string,offset:number){
 const params=new URLSearchParams({q,limit:'20',offset:String(offset)});
 if(filter)params.set(kind==='companies'?'status':'account_type',filter);
 return apiRequest<{items:(CompanyEntry|UserEntry)[];total:number}>('/platform/directory/'+kind+'?'+params,token);
}
