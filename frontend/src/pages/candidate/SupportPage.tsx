import {useCallback,useState} from 'react';
import {candidateApi} from '../../api/candidate.api';
import {useResource} from '../../hooks/useResource';
import {useAction} from '../../hooks/useAction';
import ActionStatus from '../../components/ActionStatus';
export default function SupportPage({accessToken}:{accessToken:string}){
 const [rev,refresh]=useState(0),[subject,setSubject]=useState(''),[message,setMessage]=useState(''),[company,setCompany]=useState('');
 const list=useResource(useCallback(()=>candidateApi.tickets(accessToken),[accessToken]),rev),jobs=useResource(useCallback(()=>candidateApi.jobs(accessToken),[accessToken]),0),a=useAction();
 const companies=[...new Map(jobs.data?.jobs.map(j=>[j.organization_id,j.company_name])||[]).entries()];
 return <section><h1>Support</h1><form className="portal-card profile-form" onSubmit={e=>{e.preventDefault();void a.run(async()=>{await candidateApi.ticket(accessToken,subject,message,company);setSubject('');setMessage('');refresh(n=>n+1);a.setNotice('Ticket submitted.')})}}><label>Destination<select value={company} onChange={e=>setCompany(e.target.value)}><option value="">TalentX support</option>{companies.map(([id,name])=><option key={id} value={id}>{name} HR</option>)}</select></label><label>Subject<input required minLength={3} maxLength={200} value={subject} onChange={e=>setSubject(e.target.value)}/></label><label>Message<textarea required minLength={5} maxLength={4000} value={message} onChange={e=>setMessage(e.target.value)}/></label><button disabled={a.busy}>Submit ticket</button></form><ActionStatus {...a}/>{list.error&&<p role="alert">{list.error}</p>}{list.loading&&<p>Loading tickets…</p>}<div className="interview-list">{list.data?.map(t=><article className="portal-card" key={t.ticket_id}><h3>{t.subject}</h3><p>{t.status}</p><p>{t.message}</p>{t.reply&&<p>Reply: {t.reply}</p>}{t.resolution&&<p>Resolution: {t.resolution}</p>}</article>)}</div></section>
}
