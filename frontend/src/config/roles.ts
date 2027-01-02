import type {Identity} from '../api/session.api';
export type Portal='candidate'|'hr'|'company'|'admin'|'supporter';
export interface Workspace {portal:Portal;tenant:string|null}
export function workspaces(identity:Identity):Workspace[]{
 if(identity.role==='platform_admin')return [{portal:'admin',tenant:null}];
 if(identity.role==='platform_supporter')return [{portal:'supporter',tenant:null}];
 if(identity.role!==null)return [];
 if(identity.account_type==='candidate'&&identity.email_verified)return [{portal:'candidate',tenant:null}];
 return identity.memberships.flatMap((m):Workspace[]=>{
 if(identity.account_type==='hr'&&m.role==='recruiter')return [{portal:'hr',tenant:m.tenant_id}];
 if(identity.account_type==='organization_admin'&&m.role==='organization_admin')return [{portal:'company',tenant:m.tenant_id}];
 if(identity.account_type==='organization_supporter'&&m.role==='supporter')return [{portal:'supporter',tenant:m.tenant_id}];
 return [];
 });
}
