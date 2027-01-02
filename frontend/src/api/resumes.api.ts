import {apiRequest,ApiError} from './client';
import {API_ROOT} from '../config/env';
export interface Resume {id:string;filename:string;content_type:string;size_bytes:number;extracted_text:string;extraction_status:'extracted'|'no_text';created_at:string;updated_at:string}
export interface ResumePage {resumes:Resume[];total:number;offset:number;limit:number}
const root='/candidates/resumes';
const item=(id:string)=>root+'/'+encodeURIComponent(id);
export const resumeApi={
 list:(token:string,offset:number,signal?:AbortSignal)=>apiRequest<ResumePage>(root+'?limit=20&offset='+offset,token,{signal}),
 get:(token:string,id:string,signal?:AbortSignal)=>apiRequest<Resume>(item(id),token,{signal}),
 upload:(token:string,file:File)=>{const body=new FormData();body.append('file',file);return apiRequest<Resume>(root,token,{method:'POST',body});},
 remove:(token:string,id:string)=>apiRequest<void>(item(id),token,{method:'DELETE'}),
 process:(token:string,id:string)=>apiRequest<unknown>(item(id)+'/process',token,{method:'POST'}),
 async download(token:string,resume:Resume){
  const response=await fetch(API_ROOT+item(resume.id)+'/download',{headers:{Authorization:'Bearer '+token},cache:'no-store',credentials:'omit',redirect:'error'});
  if(!response.ok)throw new ApiError(response.status,'Unable to download resume.');
  const type=response.headers.get('Content-Type')?.split(';')[0];
  if(type!==resume.content_type)throw new Error('Unexpected download format.');
  const url=URL.createObjectURL(await response.blob());
  const link=document.createElement('a');link.href=url;link.download=resume.filename.replace(/[\\/\x00-\x1f]/g,'_');document.body.appendChild(link);link.click();link.remove();window.setTimeout(()=>URL.revokeObjectURL(url),1000);
 }
};
