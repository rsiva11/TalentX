import {apiRequest} from './client';
import {binary,downloadBlob} from './candidate.api';
export interface Content {full_name:string;email:string;phone:string;location:string;linkedin:string;summary:string;skills:string[];experience:{role:string;company:string;dates:string;bullets:string[]}[];education:{degree:string;institution:string;dates:string}[];projects:{title:string;details:string}[]}
export interface Draft {id:string;template_id:string;content:Content;source_resume_id:string|null}
export interface Template {id:string;name:string;description:string;suitable_for:string}
const root='/candidates/resume-builder';
export const builderApi={
 templates:(t:string)=>apiRequest<Template[]>(root+'/templates',t),
 drafts:(t:string)=>apiRequest<Draft[]>(root+'/drafts',t),
 get:(t:string,id:string)=>apiRequest<Draft>(root+'/drafts/'+encodeURIComponent(id),t),
 save:(t:string,id:string,template_id:string,content:Content,source_resume_id:string|null)=>apiRequest<Draft>(root+'/drafts'+(id?'/'+encodeURIComponent(id):''),t,{method:id?'PUT':'POST',body:JSON.stringify({template_id,content,source_resume_id})}),
 async download(t:string,kind:'templates'|'drafts',id:string,format:'pdf'|'docx'){const blob=await binary(t,root+'/'+kind+'/'+encodeURIComponent(id)+'/download?format='+format,[format==='pdf'?'application/pdf':'application/vnd.openxmlformats-officedocument.wordprocessingml.document']);downloadBlob(blob,'talentx-resume.'+format)}
};
