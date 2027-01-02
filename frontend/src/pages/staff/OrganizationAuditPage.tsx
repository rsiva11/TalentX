import {useCallback,useState} from 'react';
import {workforceApi} from '../../api/workforce.api';
import {useResource} from '../../hooks/useResource';
export default function OrganizationAuditPage({token,tenant}:{token:string;tenant:string}){
 const [offset,setOffset]=useState(0),[rev,refresh]=useState(0);
 const list=useResource(useCallback(()=>workforceApi.audit(token,tenant,offset),[token,tenant,offset]),rev);
 return <section><p>Recorded audit events for this organization only. This is a bounded history, not a complete activity or guardrail monitoring system.</p><button className="secondary" disabled={list.loading} onClick={()=>refresh(n=>n+1)}>Refresh activity</button>{list.loading&&<p role="status">Loading audit history…</p>}{list.error&&<p role="alert" className="error">{list.error}</p>}{list.data?.length===0&&<p>No recorded events on this page.</p>}<div className="interview-list">{list.data?.map(v=><article className="portal-card" key={v.id}><h3>{v.event}</h3><p>{new Date(v.occurred_at).toLocaleString()}</p><small>Actor: {v.actor_id||'System'} · Target: {v.target_id||'Not recorded'}</small></article>)}</div><div className="pagination"><button disabled={!offset||list.loading} onClick={()=>setOffset(n=>Math.max(0,n-50))}>Previous</button><span>Page {offset/50+1}</span><button disabled={!list.data||list.data.length<50||offset+50>10000||list.loading} onClick={()=>setOffset(n=>n+50)}>Next</button></div></section>
}
