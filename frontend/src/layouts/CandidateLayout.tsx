import {useEffect,useState,type ReactNode} from 'react';
export default function CandidateLayout({children,onLogout,path,navigate}:{children:ReactNode;onLogout:()=>void;path:string;navigate:(path:string)=>void}){
 const links=[['Find jobs','/candidate/jobs'],['My profile','/candidate/profile'],['My resumes','/candidate/resumes'],['Interviews','/candidate/interviews'],['Notifications','/candidate/notifications']];
 const [menu,setMenu]=useState(false);
 useEffect(()=>setMenu(false),[path]);
 return <div className="app-shell"><header className="site-header"><a className="brand" href="/candidate/jobs" onClick={e=>{e.preventDefault();navigate('/candidate/jobs')}}>Talent<span>X</span></a>
 <nav aria-label="Candidate navigation">{links.map(([label,url])=><a key={url} href={url} aria-current={path===url?'page':undefined} onClick={e=>{e.preventDefault();navigate(url)}}>{label}</a>)}</nav>
 <div className="header-actions"><button className="icon-button" aria-label="Notifications" onClick={()=>navigate('/candidate/notifications')}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/></svg></button><div className="account-menu"><button className="icon-button" aria-label="Account menu" aria-expanded={menu} onClick={()=>setMenu(v=>!v)}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/></svg></button>{menu&&<div className="menu-panel"><button className="secondary" onClick={()=>navigate('/candidate/profile')}>My profile</button><button onClick={onLogout}>Sign out</button></div>}</div></div></header><main>{children}</main></div>
}
