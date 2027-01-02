import {useCallback,useState} from 'react';
import {departmentsApi,type Department} from '../../api/departments.api';
import {useResource} from '../../hooks/useResource';
import {useAction} from '../../hooks/useAction';
import ActionStatus from '../../components/ActionStatus';
const blank:Department={id:'',name:'',description:'',status:'active'};
export default function DepartmentsPage({token,tenant}:{token:string;tenant:string}){
 const [rev,refresh]=useState(0),[draft,setDraft]=useState<Department>(blank);
 const a=useAction(),list=useResource(useCallback(()=>departmentsApi.list(token,tenant),[token,tenant]),rev);
 return <section><p>Maintain the organization department catalogue. Archiving preserves history. Existing workforce labels are not automatically renamed or reassigned.</p><ActionStatus {...a}/>{list.error&&<p role="alert">{list.error}</p>}{list.loading&&<p>Loading departments…</p>}
 <form className="portal-card profile-form" onSubmit={e=>{e.preventDefault();if(!window.confirm('Save department changes?'))return;void a.run(async()=>{await departmentsApi.save(token,tenant,draft);setDraft(blank);refresh(n=>n+1);a.setNotice('Department saved.')})}}><h2>{draft.id?'Edit department':'New department'}</h2><label>Name<input required minLength={2} maxLength={120} value={draft.name} disabled={a.busy} onChange={e=>setDraft(v=>({...v,name:e.target.value}))}/></label><label>Description<textarea maxLength={1000} value={draft.description} disabled={a.busy} onChange={e=>setDraft(v=>({...v,description:e.target.value}))}/></label>{draft.id&&<label>Status<select value={draft.status} onChange={e=>setDraft(v=>({...v,status:e.target.value as Department['status']}))}><option value="active">Active</option><option value="archived">Archived</option></select></label>}<button disabled={a.busy}>Save department</button>{draft.id&&<button type="button" className="secondary" disabled={a.busy} onClick={()=>setDraft(blank)}>Cancel</button>}</form><div className="job-grid">{list.data?.map(d=><article className="job-card" key={d.id}><h3>{d.name}</h3><p>{d.description}</p><p>{d.status}</p><button disabled={a.busy} onClick={()=>setDraft({...d})}>Edit</button></article>)}</div></section>
}
