import {useEffect,useRef,useState} from 'react';
import {revokeSession} from './api/client';
import {renewSession,type AuthenticatedSession} from './api/session.api';
import {workspaces,type Workspace} from './config/roles';
import AuthPage from './pages/auth/AuthPage';
import CandidateLayout from './layouts/CandidateLayout';
import CandidateRoutes from './routes/CandidateRoutes';
import StaffRoutes from './routes/StaffRoutes';
export default function App(){
 const current=useRef<AuthenticatedSession|null>(null);
 const [session,setSession]=useState<AuthenticatedSession|null>(null);
 const [workspace,setWorkspace]=useState<Workspace|null>(null);
 const [path,setPath]=useState(window.location.pathname);
 useEffect(()=>{const pop=()=>setPath(window.location.pathname);window.addEventListener('popstate',pop);return()=>window.removeEventListener('popstate',pop);},[]);
 function navigate(next:string){if(next!==window.location.pathname)window.history.pushState({},'',next);setPath(next);}
 function choose(w:Workspace){setWorkspace(w);navigate(w.portal==='candidate'?'/candidate/jobs':'/'+w.portal);}
 function login(s:AuthenticatedSession){current.current=s;setSession(s);const available=workspaces(s.identity);if(available.length===1)choose(available[0]);else setWorkspace(null);}
 useEffect(()=>{if(!session)return;const timer=window.setTimeout(()=>{if(current.current!==session)return;void renewSession(session).then(next=>{if(current.current!==session){void revokeSession(next).catch(()=>undefined);return;}current.current=next;setSession(next);setWorkspace(w=>w&&workspaces(next.identity).some(v=>v.portal===w.portal&&v.tenant===w.tenant)?w:null);}).catch(()=>{if(current.current===session){current.current=null;setSession(null);setWorkspace(null);void revokeSession(session).catch(()=>undefined);}})},Math.min(Math.max(1000,(session.expires_in-Math.min(30,session.expires_in/2))*1000),2147483647));return()=>window.clearTimeout(timer);},[session]);
 function logout(){const previous=current.current;current.current=null;setSession(null);setWorkspace(null);if(previous)void revokeSession(previous).catch(()=>undefined);}
 if(!session)return <AuthPage onLogin={login}/>;
 if(!workspace)return <main className="login-page"><section className="login-card"><h1>Choose your workspace</h1><p>{session.identity.email}</p>{workspaces(session.identity).map(w=><button key={w.portal+':'+w.tenant} onClick={()=>choose(w)}>{w.portal} {w.tenant}</button>)}{!workspaces(session.identity).length&&<p role="alert">No active workspace is assigned. Contact your administrator.</p>}<button className="secondary" onClick={logout}>Sign out</button></section></main>;
 if(workspace.portal==='candidate')return <CandidateLayout path={path} navigate={navigate} onLogout={logout}><CandidateRoutes accessToken={session.access_token} path={path} navigate={navigate}/></CandidateLayout>;
 return <StaffRoutes key={workspace.portal+':'+workspace.tenant} workspace={workspace} token={session.access_token} email={session.identity.email} onLogout={logout} onSwitch={workspaces(session.identity).length>1?()=>setWorkspace(null):undefined}/>;
}
