import {useEffect,useState} from 'react';
import {revokeSession,type Session} from './api/client';
import AuthPage from './pages/candidate/AuthPage';
import CandidateLayout from './layouts/CandidateLayout';
import CandidateRoutes from './routes/CandidateRoutes';
export default function App(){
 const [session,setSession]=useState<Session|null>(null);
 const [path,setPath]=useState(window.location.pathname);
 useEffect(()=>{const pop=()=>setPath(window.location.pathname);window.addEventListener('popstate',pop);return()=>window.removeEventListener('popstate',pop);},[]);
 function navigate(next:string){if(next!==window.location.pathname)window.history.pushState({},'',next);setPath(next);}
 function login(s:Session){setSession(s);if(!['/candidate/profile','/candidate/interviews','/candidate/jobs','/candidate/notifications','/candidate/resumes'].includes(path))navigate('/candidate/jobs');}
 useEffect(()=>{if(!session)return;const timer=window.setTimeout(()=>{setSession(null);void revokeSession(session).catch(()=>undefined);},Math.min(session.expires_in*1000,2147483647));return()=>window.clearTimeout(timer);},[session]);
 function logout(){const previous=session;setSession(null);if(previous)void revokeSession(previous).catch(()=>undefined);}
 if(!session)return <AuthPage onLogin={login}/>;
 return <CandidateLayout path={path} navigate={navigate} onLogout={logout}><CandidateRoutes accessToken={session.access_token} path={path} navigate={navigate}/></CandidateLayout>;
}
