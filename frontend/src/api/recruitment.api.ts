import {apiRequest} from './client';
import {org} from './staff.api';
import type {Assessment,Attempt} from './candidate.api';
export interface Interview {id:string;application_id:string;status:string;sent_at:string|null;expires_at:string|null;instructions:string;feedback:{rating:number;notes:string;recommendation:string}|null}
export interface Hiring {id:string;application_id:string;status:string;justification:string;decision_reason:string|null}
export interface Email {id:string;application_id:string;kind:string;status:string;content_hash:string;attempts:number}
export interface Preview extends Email {recipient:string;subject:string;body:string}
export interface Question {prompt:string;options:string[];correct_index:number;points:number}
export interface ManagedAssessment extends Assessment {status:string;answer_key:number[]}
export interface PublicAssessment extends Assessment {status:string}
export interface EvidenceFinding {code:string;detail:string;source:'job'|'assessment'|'interview'|'system';reference_id:string|null}
export interface EvaluatorReport {evaluator:string;status:string;findings:EvidenceFinding[]}
export interface PanelReport {application_id:string;job_id:string;technical:EvaluatorReport;collaboration:EvaluatorReport;skeptical:EvaluatorReport;review_required:boolean;unresolved_questions:string[];moderator_summary:string;advisory_only:boolean}
export interface Workflow {thread_id:string;status:string;report?:unknown;review?:unknown}
const enc=encodeURIComponent;
export function recruitmentApi(t:string,tenant:string){
 const root=org(tenant);
 const get=<T>(p:string)=>apiRequest<T>(root+p,t);
 const write=<T>(p:string,body?:unknown,method='POST')=>apiRequest<T>(root+p,t,{method,...(body===undefined?{}:{body:JSON.stringify(body)})});
 return {
 interviews:(offset:number)=>get<{interviews:Interview[];total:number}>('/interviews?limit=20&offset='+offset),
 interview:(id:string)=>get<Interview>('/interviews/'+enc(id)),
 schedule:(application_id:string,meeting_url:string,instructions:string)=>write<Interview>('/interviews',{application_id,meeting_url,instructions}),
 feedback:(id:string,rating:number,notes:string,recommendation:string)=>write<Interview>('/interviews/'+enc(id)+'/feedback',{rating,notes,recommendation}),
 assessments:(job:string)=>get<PublicAssessment[]>('/jobs/'+enc(job)+'/assessments'),
 createAssessment:(job_id:string,title:string,instructions:string,questions:Question[])=>write<ManagedAssessment>('/assessments',{job_id,title,instructions,questions}),
 generate:(job_id:string,count:number,difficulty:string)=>write<ManagedAssessment>('/assessments/generate',{job_id,count,difficulty}),
 reviewAssessment:(id:string,questions:Question[])=>write<ManagedAssessment>('/assessments/'+enc(id)+'/review',questions,'PUT'),
 assessmentAction:(id:string,action:'publish'|'close')=>write<PublicAssessment>('/assessments/'+enc(id)+'/'+action),
 results:(id:string,offset:number)=>get<{attempts:(Attempt&{id:string;application_id:string})[];total:number}>('/assessments/'+enc(id)+'/results?limit=20&offset='+offset),
 hiring:(offset:number)=>get<{items:Hiring[];total:number}>('/hiring/recommendations?limit=20&offset='+offset),
 hiringDetail:(id:string)=>get<Hiring>('/hiring/recommendations/'+enc(id)),
 recommend:(application_id:string,justification:string)=>write<Hiring>('/hiring/recommendations',{application_id,justification}),
 decide:(id:string,decision:'approved'|'declined',reason:string)=>write<Hiring>('/hiring/recommendations/'+enc(id)+'/decision',{decision,reason}),
 emails:(offset:number)=>get<Email[]>('/recruitment-emails?limit=20&offset='+offset),
 preview:(id:string)=>get<Preview>('/recruitment-emails/'+enc(id)+'/preview'),
 draft:(body:{kind:string;application_id:string;resource_id:string|null;offer_text:string|null})=>write<Preview>('/recruitment-emails',body),
 approve:(id:string,content_hash:string)=>write<Email>('/recruitment-emails/'+enc(id)+'/approve',{content_hash}),
 cancelEmail:(id:string)=>write<Email>('/recruitment-emails/'+enc(id)+'/cancel'),
 panel:(application:string)=>get<PanelReport>('/applications/'+enc(application)+'/debate-panel'),
 start:(application:string)=>write<Workflow>('/applications/'+enc(application)+'/workflows'),
 workflow:(id:string)=>get<Workflow>('/workflows/'+enc(id)),
 review:(id:string,approved:boolean,note:string)=>write<Workflow>('/workflows/'+enc(id)+'/review',{approved,note}),
 workflowAction:(id:string,action:'cancel'|'recover')=>write<Workflow>('/workflows/'+enc(id)+'/'+action)
 };
}
