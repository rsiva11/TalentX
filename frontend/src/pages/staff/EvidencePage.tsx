import {useCallback,useState} from 'react';
import {recruitmentApi,type Workflow,type PanelReport} from '../../api/recruitment.api';
import {staffApi} from '../../api/staff.api';
import {useResource} from '../../hooks/useResource';
import {useAction} from '../../hooks/useAction';
import PanelEvidenceReport from '../../components/PanelEvidenceReport';
import ActionStatus from '../../components/ActionStatus';
export default function EvidencePage({token,tenant}:{token:string;tenant:string}){
 const api=recruitmentApi(token,tenant),a=useAction();
 const [application,setApplication]=useState(''),[thread,setThread]=useState(''),[workflow,setWorkflow]=useState<Workflow|null>(null),[panel,setPanel]=useState<PanelReport|null>(null),[note,setNote]=useState('');
 const apps=useResource(useCallback(()=>staffApi.applications(token,tenant),[token,tenant]),0);
 function update(w:Workflow){setWorkflow(w);setThread(w.thread_id)}
 return <section><p>Recruitment evidence is advisory. Acknowledging a report does not approve employment or send communications.</p><ActionStatus {...a}/>{apps.error&&<p role="alert">{apps.error}</p>}
 <div className="portal-card profile-form"><label>Application<select value={application} disabled={a.busy} onChange={e=>{setApplication(e.target.value);setPanel(null);setWorkflow(null);setThread('')}}><option value="">Select application</option>{apps.data?.applications.map(x=><option key={x.id} value={x.id}>{x.job_title} — {x.id}</option>)}</select></label><button disabled={!application||a.busy} onClick={()=>void a.run(async()=>setPanel(await api.panel(application)))}>View multi-agent debate</button><button disabled={!application||a.busy} onClick={()=>void a.run(async()=>update(await api.start(application)))}>Start evidence workflow</button></div>
 {panel!==null&&<PanelEvidenceReport report={panel}/>}
 <form className="portal-card profile-form" onSubmit={e=>{e.preventDefault();void a.run(async()=>update(await api.workflow(thread)))}}><label>Workflow reference<input required value={thread} onChange={e=>setThread(e.target.value)}/></label><button disabled={a.busy}>Retrieve workflow status</button></form>
 {workflow&&<article className="portal-card"><h2>{workflow.status}</h2><p>Workflow: {workflow.thread_id}</p><pre className="resume-text">{JSON.stringify(workflow,null,2)}</pre>{workflow.status==='pending_review'&&<div className="profile-form"><label>Review note<textarea maxLength={1000} value={note} onChange={e=>setNote(e.target.value)}/></label><div className="resume-actions">{[true,false].map(v=><button key={String(v)} disabled={a.busy} onClick={()=>{if(window.confirm(v?'Acknowledge this evidence report?':'Decline this review?'))void a.run(async()=>update(await api.review(workflow.thread_id,v,note)))}}>{v?'Acknowledge evidence':'Decline review'}</button>)}</div></div>}{['running','pending_review','recovery_required'].includes(workflow.status)&&<button className="secondary" disabled={a.busy} onClick={()=>{if(window.confirm('Request workflow cancellation?'))void a.run(async()=>update(await api.workflowAction(workflow.thread_id,'cancel')))}}>Cancel workflow</button>}{workflow.status==='recovery_required'&&<button disabled={a.busy} onClick={()=>void a.run(async()=>update(await api.workflowAction(workflow.thread_id,'recover')))}>Inspect recovery checkpoint</button>}</article>}</section>
}
