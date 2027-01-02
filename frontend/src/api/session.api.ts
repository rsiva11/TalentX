import {apiRequest,revokeSession,type Session} from './client';
export interface Identity {id:string;email:string;role:string|null;account_type:string|null;email_verified:boolean;memberships:{tenant_id:string;role:string}[]}
export interface AuthenticatedSession extends Session {identity:Identity}
export async function signIn(email:string,password:string):Promise<AuthenticatedSession>{
 const session=await apiRequest<Session>('/auth/login','',{method:'POST',body:JSON.stringify({email,password})});
 try {const identity=await apiRequest<Identity>('/auth/me',session.access_token);return {...session,identity};}
 catch(e){await revokeSession(session).catch(()=>undefined);throw e;}
}

export async function renewSession(previous:AuthenticatedSession):Promise<AuthenticatedSession>{
 const next=await apiRequest<Session>('/auth/refresh','',{method:'POST',body:JSON.stringify({refresh_token:previous.refresh_token})});
 try{const identity=await apiRequest<Identity>('/auth/me',next.access_token);if(identity.id!==previous.identity.id)throw new Error('Session identity changed.');return {...next,identity};}
 catch(e){await revokeSession(next).catch(()=>undefined);throw e;}
}
