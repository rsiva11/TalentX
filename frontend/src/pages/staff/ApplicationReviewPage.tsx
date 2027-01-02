import {useCallback,useState} from 'react';
import {applicationReviewApi,transitions,type ApplicationStatus} from '../../api/applicationReview.api';
import {staffApi} from '../../api/staff.api';
import type {Application} from '../../api/candidate.api';
import {useResource} from '../../hooks/useResource';
import {useAction} from '../../hooks/useAction';
import ActionStatus from '../../components/ActionStatus';
export default function ApplicationReviewPage({token,tenant,canWrite}:{token:string;tenant:string;canWrite:boolean}){
 const [offset,setOffset]=useState(0),[revision,refresh]=useState(0),[status,setStatus]=useState(''),[job,setJob]=useState(''),[selected,setSelected]=useState<Application|null>(null),[next,setNext]=useState<ApplicationStatus|' none'>(' none'),[reason,setReason]=useState('');
 const a=useAction(),api=applicationReviewApi(token,tenant);
 const list=useResource(useCallback(()=>applicationReviewApi(token,tenant).list(offset,status,job),[token,tenant,offset,status,job]),revision);
 const jobs=useResource(useCallback(()=>staffApi.jobs(token,tenant),[token,tenant]),0);
 function reset(){setOffset(0);setSelected(null);setNext(' none');setReason('')}
 const options=selected?transitions[selected.status as ApplicationStatus]||[]:[];
 return <section><div className="portal-card job-search"><label>Job<select disabled={a.busy} value={job} onChange={e=>{setJob(e.target.value);reset()}}><option value="">All jobs</option>{jobs.data?.jobs.map(j=><option key={j.id} value={j.id}>{j.title}</option>)}</select></label><label>Status<select disabled={a.busy} value={status} onChange={e=>{setStatus(e.target.value);reset()}}><option value="">All statuses</option>{Object.keys(transitions).map(v=><option key={v} value={v}>{v.replaceAll('_',' ')}</option>)}</select></label><button className="secondary" disabled={a.busy} onClick={()=>refresh(n=>n+1)}>Refresh</button></div>
 <ActionStatus {...a}/>{(list.error||jobs.error)&&<p role="alert" className="error">{list.error||jobs.error}</p>}{list.loading&&<p>Loading applications…</p>}{list.data?.total===0&&<p>No matching applications.</p>}
 <div className="job-grid">{list.data?.applications.map(v=><article className="job-card" key={v.id}><h3>{v.job_title}</h3><p>{v.status.replaceAll('_',' ')}</p><p>{new Date(v.submitted_at).toLocaleDateString()}</p><small>{v.id}</small><button disabled={a.busy} onClick={()=>void a.run(async()=>{setSelected(await api.get(v.id));setNext(' none');setReason('')})}>Review application</button></article>)}</div>
 {list.data&&<div className="pagination"><button disabled={!offset||a.busy} onClick={()=>setOffset(n=>Math.max(0,n-20))}>Previous</button><span>{list.data.total} applications</span><button disabled={offset+20>=list.data.total||offset+20>10000||a.busy} onClick={()=>setOffset(n=>n+20)}>Next</button></div>}
 {selected&&<article className="portal-card"><h2>{selected.job_title}</h2><p>Current status: {selected.status.replaceAll('_',' ')}</p><h3>Cover letter</h3><p className="instructions">{selected.cover_letter||'No cover letter supplied.'}</p><h3>Status history</h3>{selected.status_history.map((v,i)=><p key={i}>{v.status} · {new Date(v.changed_at).toLocaleString()}</p>)}
 {canWrite&&options.length>0&&<form className="profile-form" onSubmit={e=>{e.preventDefault();if(next===' none'||!options.includes(next)||!window.confirm('Record this human-reviewed application status?'))return;void a.run(async()=>{setSelected(await api.update(selected.id,next,reason));setNext(' none');setReason('');refresh(n=>n+1);a.setNotice('Application status updated.')})}}><label>Next status<select required value={next} onChange={e=>setNext(e.target.value as ApplicationStatus|' none')}><option value=" none">Select status</option>{options.map(v=><option key={v} value={v}>{v.replaceAll('_',' ')}</option>)}</select></label><label>Human review reason<textarea required={next==='rejected'} minLength={next==='rejected'?10:0} maxLength={3000} value={reason} onChange={e=>setReason(e.target.value)}/></label><button disabled={a.busy||next===' none'}>Record status</button></form>}<button className="secondary" onClick={()=>setSelected(null)}>Close details</button></article>}</section>
}
