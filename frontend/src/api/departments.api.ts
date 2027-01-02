import {apiRequest} from './client';
import {org} from './staff.api';
export interface Department {id:string;name:string;description:string;status:'active'|'archived'}
export const departmentsApi={
 list:(t:string,tenant:string)=>apiRequest<Department[]>(org(tenant)+'/departments',t),
 save:(t:string,tenant:string,d:Department)=>apiRequest<Department>(org(tenant)+'/departments'+(d.id?'/'+encodeURIComponent(d.id):''),t,{method:d.id?'PATCH':'POST',body:JSON.stringify({name:d.name,description:d.description,...(d.id?{status:d.status}:{})})})
};
