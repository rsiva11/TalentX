import { apiRequest, type Profile } from './client';
export const getProfile = (token:string, signal?:AbortSignal) => apiRequest<Profile>('/candidates/profile',token,{signal});
export const saveProfile = (token:string, profile:Profile, create:boolean) => apiRequest<Profile>('/candidates/profile',token,{method:create?'POST':'PATCH',body:JSON.stringify(profile)});
