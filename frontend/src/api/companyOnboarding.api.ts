import {apiRequest} from './client';
export const companyOnboardingApi={
 apply:(body:{name:string;admin_name:string;admin_email:string;website:string|null;description:string})=>apiRequest<{organization_id:string;status:string}>('/organizations/apply','',{method:'POST',body:JSON.stringify(body)}),
 activate:(token:string,password:string)=>apiRequest<{status:string}>('/organizations/admin/activate','',{method:'POST',body:JSON.stringify({token,password})}),
 activateHR:(token:string,full_name:string,password:string)=>apiRequest<{status:string}>('/hr/activate','',{method:'POST',body:JSON.stringify({token,full_name,password})}),
 activateSupporter:(token:string,password:string)=>apiRequest<{status:string}>('/supporters/activate','',{method:'POST',body:JSON.stringify({token,password})})
};
