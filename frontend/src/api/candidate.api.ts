import {apiRequest,ApiError} from './client';
import {API_ROOT} from '../config/env';
import type {Job,JobPage} from './jobs.api';
import type {ResumePage} from './resumes.api';
const id=encodeURIComponent;
export interface Application {id:string;job_id:string;job_title:string;status:string;submitted_at:string;cover_letter:string;status_history:{status:string;changed_at:string}[]}
export interface Assessment {id:string;title:string;instructions:string;questions:{number:number;prompt:string;options:string[];points:number}[];total_points:number}
export interface Attempt {score:number;total_points:number;submitted_at:string}
export interface ATS {score:number;disclaimer:string;matched_skills:string[];missing_skills:string[];checks:Record<string,number>;suggestions:{area:string;priority:string;message:string}[]}
export interface Career {job_title:string;coverage:number;notice:string;actions:{skill:string;priority:string;activity:string;evidence_of_progress:string}[]}
export interface Recommendations {disclaimer:string;suggestions:{job_id:string;title:string;company_name:string;documented_coverage:number;skills_matched:string[]}[]}
export interface MockSession {id:string;job_title:string;status:'active'|'completed';question:string|null;current_question:number|null;question_count:number;turns:{number:number;question:string;answer:string}[];notice:string}
export interface PracticeFeedback {notice:string;turns:{number:number;question:string;word_count:number;suggestions:string[]}[]}
export interface Ticket {ticket_id:string;subject:string;message:string;status:string;reply:string|null;resolution:string|null}
const post=<T>(path:string,t:string,body:unknown)=>apiRequest<T>(path,t,{method:'POST',body:JSON.stringify(body)});
const app=(a:string)=>'/applications/me/'+id(a);
const mock=(s:string)=>'/candidates/mock-interviews/'+id(s);
export const candidateApi={
 jobs:(t:string)=>apiRequest<JobPage>('/jobs?limit=100',t),
 job:(t:string,j:string)=>apiRequest<Job>('/jobs/'+id(j),t),
 resumes:(t:string)=>apiRequest<ResumePage>('/candidates/resumes?limit=100',t),
 apply:(t:string,j:string,cover_letter:string)=>post<Application>('/jobs/'+id(j)+'/applications',t,{cover_letter}),
 applications:(t:string,offset:number)=>apiRequest<{applications:Application[];total:number}>('/applications/me?limit=20&offset='+offset,t),
 application:(t:string,a:string)=>apiRequest<Application>(app(a),t),
 assessments:(t:string,a:string)=>apiRequest<Assessment[]>(app(a)+'/assessments',t),
 submit:(t:string,a:string,b:string,answers:{number:number;selected_index:number}[])=>post<Attempt>(app(a)+'/assessments/'+id(b)+'/submit',t,{answers}),
 result:(t:string,a:string,b:string)=>apiRequest<Attempt>(app(a)+'/assessments/'+id(b)+'/result',t),
 ats:(t:string,r:string,j:string)=>apiRequest<ATS>('/candidates/resumes/'+id(r)+'/ats'+(j?'?job_id='+id(j):''),t),
 chat:(t:string,r:string,j:string,question:string)=>post<{answer:string;disclaimer:string}>('/candidates/resume-intelligence/resumes/'+id(r)+'/chat',t,{question,...(j?{job_id:j}:{})}),
 career:(t:string,r:string,j:string)=>apiRequest<Career>('/candidates/career/jobs/'+id(j)+'/resumes/'+id(r)+'/plan',t),
 recommend:(t:string,r:string)=>apiRequest<Recommendations>('/candidates/job-intelligence/resumes/'+id(r)+'/recommendations',t),
 start:(t:string,j:string,question_count:number)=>post<MockSession>('/candidates/mock-interviews',t,{job_id:j,question_count}),
 feedback:(t:string,s:string)=>apiRequest<PracticeFeedback>(mock(s)+'/feedback',t),
 session:(t:string,s:string)=>apiRequest<MockSession>(mock(s),t),
 answer:(t:string,s:string,answer:string)=>post<MockSession>(mock(s)+'/answer',t,{answer}),
 audio:(t:string,s:string,file:File)=>{const body=new FormData();body.append('file',file);return apiRequest<MockSession>(mock(s)+'/answer/audio',t,{method:'POST',body});},
 end:(t:string,s:string)=>apiRequest<void>(mock(s),t,{method:'DELETE'}),
 questionAudio:(t:string,s:string)=>binary(t,mock(s)+'/question/audio',['audio/wav']),
 tickets:(t:string)=>apiRequest<Ticket[]>('/support/tickets/me',t),
 ticket:(t:string,subject:string,message:string,organization_id:string)=>post<Ticket>('/support/tickets',t,{subject,message,destination:organization_id?'company_hr':'talentx_support',organization_id:organization_id||null})
};
export async function binary(token:string,path:string,types:string[]):Promise<Blob>{
 const res=await fetch(API_ROOT+path,{headers:{Authorization:'Bearer '+token},cache:'no-store',credentials:'omit',redirect:'error'});
 if(!res.ok)throw new ApiError(res.status,'Unable to retrieve file.');
 if(!types.includes(res.headers.get('Content-Type')?.split(';')[0]||''))throw new Error('Unexpected file format.');
 return res.blob();
}
export function downloadBlob(blob:Blob,name:string){const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();window.setTimeout(()=>URL.revokeObjectURL(url),1000);}
