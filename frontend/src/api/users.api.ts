import { apiRequest, type Profile } from './client';
export const getProfile = (token:string, signal?:AbortSignal) => apiRequest<Profile>('/candidates/profile',token,{signal});
export const saveProfile = (token:string, profile:Profile, create:boolean) => apiRequest<Profile>('/candidates/profile',token,{method:create?'POST':'PATCH',body:JSON.stringify(profile)});

export const deleteProfile=(token:string)=>apiRequest<void>('/candidates/profile',token,{method:'DELETE'});
export const uploadPicture=(token:string,file:File)=>{const body=new FormData();body.append('file',file);return apiRequest<Profile>('/candidates/profile/picture',token,{method:'PUT',body})};
export const deletePicture=(token:string)=>apiRequest<void>('/candidates/profile/picture',token,{method:'DELETE'});
