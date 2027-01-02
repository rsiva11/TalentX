import {apiRequest} from './client';
import {org} from './staff.api';
export interface StaffMember {id:string;user_id:string;full_name:string;email:string;status:'active'|'suspended';department:string}
export interface AuditEvent {id:string;event:string;actor_id:string|null;target_id:string|null;tenant_id:string|null;occurred_at:string}
export const workforceApi={
 list:(token:string,tenant:string,offset:number)=>apiRequest<{members:StaffMember[];total:number}>(org(tenant)+'/workforce?limit=20&offset='+offset,token),
 update:(token:string,tenant:string,member:StaffMember)=>apiRequest<StaffMember>(org(tenant)+'/workforce/'+encodeURIComponent(member.id),token,{method:'PATCH',body:JSON.stringify({status:member.status,department:member.department})}),
 audit:(token:string,tenant:string,offset:number)=>apiRequest<AuditEvent[]>(org(tenant)+'/audit?limit=50&offset='+offset,token)
};
