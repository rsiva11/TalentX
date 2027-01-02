import {useCallback,useState} from 'react';
import {recruitmentCounts} from '../../api/analytics.api';
import {useResource} from '../../hooks/useResource';
const format=(s:string)=>s.replaceAll('_',' ');
function Breakdown({title,items}:{title:string;items:readonly {status:string;total:number}[]}){
 const sum=items.reduce((n,v)=>n+v.total,0);
 return <article className="portal-card"><h2>{title}</h2><p className="metric-value">{sum}</p>{items.map(v=><div key={v.status} className="metric-row"><div className="section-line"><span>{format(v.status)}</span><b>{v.total}</b></div><progress aria-label={format(v.status)} max={Math.max(sum,1)} value={v.total}/></div>)}</article>
}
export default function RecruitmentDashboard({token,tenant,onNavigate}:{token:string;tenant:string;onNavigate:(s:string)=>void}){
 const [revision,refresh]=useState(0);
 const report=useResource(useCallback(()=>recruitmentCounts(token,tenant),[token,tenant]),revision);
 const data=report.data;
 return <section><div className="section-line"><p>Organization recruitment overview · current status counts</p><button className="secondary" disabled={report.loading} onClick={()=>refresh(n=>n+1)}>Refresh metrics</button></div>
 {report.loading&&<p role="status">Loading recruitment metrics…</p>}{report.error&&<p className="error" role="alert">{report.error}</p>}
 {data&&<><div className="job-grid"><Breakdown title="Jobs" items={data.jobs}/><Breakdown title="Applications" items={data.applications}/><article className="portal-card"><h2>Interviews</h2><p className="metric-value">{data.interviews}</p><h2>Hiring recommendations</h2><p className="metric-value">{data.hiring}</p></article></div><p className="eyebrow">Retrieved {new Date(data.observedAt).toLocaleString()}</p><p>Counts are queried separately from live APIs; they are not a historical trend or transactional snapshot.</p></>}
 <div className="job-grid">{['Jobs','Applications','Interviews','Hiring'].map(s=><article key={s} className="job-card"><h3>{s}</h3><button onClick={()=>onNavigate(s)}>Open {s.toLowerCase()}</button></article>)}</div></section>
}
