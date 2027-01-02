import {apiRequest,revokeSession,type Session} from './client';
export interface Identity {id:string;email:string;role:string|null;account_type:string|null;email_verified:boolean;memberships:{tenant_id:string;role:string}[]}
export interface AuthenticatedSession extends Session {identity:Identity}
export async function signIn(email:string,password:string):Promise<AuthenticatedSession>{
 const session=await apiRequest<Session>('/auth/login','',{method:'POST',body:JSON.stringify({email,password})});
 try {const identity=await apiRequest<Identity>('/auth/me',session.access_token);return {...session,identity};}
 catch(e){await revokeSession(session).catch(()=>undefined);throw e;}
}
