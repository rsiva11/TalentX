import {apiRequest} from './client';
import {staffApi} from './staff.api';
export interface SystemInfo {application:string;version:string;api_version:string;status:string}
export interface Generation {text:string;model_key:string;model_id:string;prompt_tokens:number;completion_tokens:number;latency_seconds:number;attempts:number;used_fallback:boolean}
export interface KnowledgeDocument {id:string;title:string;status:string}
export interface KnowledgeAnswer {answer:string;grounded:boolean;notice:string;citations:{document_id:string;title:string;excerpt:string}[]}
export const platformApi={
 system:(t:string)=>apiRequest<SystemInfo>('/system/info',t),
 async overview(t:string){const [system,companies,models,audit,tickets]=await Promise.all([platformApi.system(t),staffApi.pending(t),staffApi.models(t),staffApi.audit(t),staffApi.tickets(t,null,true)]);return {system,companies,models,audit,tickets}},
 generate:(t:string,prompt:string)=>apiRequest<Generation>('/platform/inference/generate',t,{method:'POST',body:JSON.stringify({prompt,max_new_tokens:128})}),
 invite:(t:string,email:string,full_name:string)=>apiRequest<{status:string}>('/platform/supporters/invite',t,{method:'POST',body:JSON.stringify({email,full_name})}),
 resend:(t:string,id:string)=>apiRequest<{notification_sent:boolean}>('/platform/organizations/'+encodeURIComponent(id)+'/resend-admin-invitation',t,{method:'POST'}),
 knowledgeCreate:(t:string,title:string,content:string)=>apiRequest<KnowledgeDocument>('/platform/knowledge',t,{method:'POST',body:JSON.stringify({title,content})}),
 knowledgeAsk:(t:string,question:string)=>apiRequest<KnowledgeAnswer>('/platform/knowledge/ask',t,{method:'POST',body:JSON.stringify({question})}),
 knowledgeDelete:(t:string,id:string)=>apiRequest<void>('/platform/knowledge/'+encodeURIComponent(id),t,{method:'DELETE'})
};
