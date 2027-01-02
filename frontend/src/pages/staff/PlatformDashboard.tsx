import {useCallback,useState} from 'react';
import {platformApi} from '../../api/platform.api';
import {useResource} from '../../hooks/useResource';
export default function PlatformDashboard({token,onNavigate}:{token:string;onNavigate:(s:string)=>void}){
 const [rev,refresh]=useState(0);
 const report=useResource(useCallback(()=>platformApi.overview(token),[token]),rev);
 const d=report.data;
 return <section><div className="section-line"><p>Platform overview · live API observations</p><button className="secondary" disabled={report.loading} onClick={()=>refresh(n=>n+1)}>Refresh</button></div>{report.loading&&<p role="status">Loading platform overview…</p>}{report.error&&<p role="alert" className="error">{report.error}</p>}
 {d&&<><div className="job-grid">{[{label:'Pending companies returned',value:d.companies.length,section:'Company approvals'},{label:'Registered models',value:d.models.length,section:'Models'},{label:'Escalated tickets returned',value:d.tickets.length,section:'Support'},{label:'Recent audit records (up to 50)',value:d.audit.length,section:'Security audit'}].map(v=><article className="portal-card" key={v.label}><h2>{v.label}</h2><p className="metric-value">{v.value}</p><button onClick={()=>onNavigate(v.section)}>View details</button></article>)}</div><article className="portal-card"><h2>API information</h2><p>{d.system.application} · {d.system.version} · API {d.system.api_version}</p><p>Reported status: {d.system.status}</p><small>This is an API response, not a dependency health check. Model catalogue entries do not certify model availability.</small></article><article className="portal-card"><h2>Recent activity</h2>{d.audit.slice(0,8).map(v=><div className="section-line" key={v.id}><span>{v.event}</span><small>{new Date(v.occurred_at).toLocaleString()}</small></div>)}</article></>}
 </section>
}
