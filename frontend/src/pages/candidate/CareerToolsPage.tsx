import {useCallback,useState} from 'react';
import {candidateApi,type ATS,type Career,type Recommendations} from '../../api/candidate.api';
import {useResource} from '../../hooks/useResource';
import {useAction} from '../../hooks/useAction';
import ActionStatus from '../../components/ActionStatus';
export default function CareerToolsPage({accessToken,mode}:{accessToken:string;mode:'ats'|'career'|'recommend'}){
 const resumes=useResource(useCallback(()=>candidateApi.resumes(accessToken),[accessToken]),0),jobs=useResource(useCallback(()=>candidateApi.jobs(accessToken),[accessToken]),0);
 const [r,setR]=useState(''),[j,setJ]=useState(''),[q,setQ]=useState(''),[ats,setATS]=useState<ATS|null>(null),[career,setCareer]=useState<Career|null>(null),[recs,setRecs]=useState<Recommendations|null>(null),[chat,setChat]=useState<{answer:string;disclaimer:string}|null>(null);
 const a=useAction();
 function reset(){setATS(null);setCareer(null);setRecs(null);setChat(null)}
 return <section><h1>{mode==='ats'?'ATS resume checker':mode==='career'?'Career Coach':'Job recommendations'}</h1><p>Private guidance based on your own resume and published jobs.</p>
 <form className="portal-card profile-form" onSubmit={e=>{e.preventDefault();reset();void a.run(async()=>{if(mode==='ats')setATS(await candidateApi.ats(accessToken,r,j));else if(mode==='career')setCareer(await candidateApi.career(accessToken,r,j));else setRecs(await candidateApi.recommend(accessToken,r))})}}>
 <label>Resume<select required value={r} disabled={a.busy} onChange={e=>{setR(e.target.value);reset()}}><option value="">Select a resume</option>{resumes.data?.resumes.map(v=><option key={v.id} value={v.id}>{v.filename}</option>)}</select></label>
 {mode!=='recommend'&&<label>Target job{mode==='ats'?' (optional)':''}<select required={mode==='career'} value={j} disabled={a.busy} onChange={e=>{setJ(e.target.value);reset()}}><option value="">Select a job</option>{jobs.data?.jobs.map(v=><option key={v.id} value={v.id}>{v.title} — {v.company_name}</option>)}</select></label>}
 {(resumes.error||jobs.error)&&<p role="alert" className="error">{resumes.error||jobs.error}</p>}<button disabled={a.busy||!r||(mode==='career'&&!j)}>Analyze</button></form>
 <ActionStatus {...a}/>
 {ats&&<article className="portal-card"><h2>Readiness: {ats.score}/100</h2><p>{ats.disclaimer}</p><progress max={100} value={ats.score}/><h3>Matched skills</h3><p>{ats.matched_skills.join(', ')||'None documented'}</p><h3>Missing evidence</h3><p>{ats.missing_skills.join(', ')||'None identified'}</p>{ats.suggestions.map((s,i)=><p key={i}><b>{s.area} · {s.priority}</b> — {s.message}</p>)}</article>}
 {mode==='ats'&&<form className="portal-card profile-form" onSubmit={e=>{e.preventDefault();void a.run(async()=>setChat(await candidateApi.chat(accessToken,r,j,q)))}}><h2>Resume assistant</h2><label>Your question<textarea required minLength={3} maxLength={1000} value={q} onChange={e=>setQ(e.target.value)}/></label><button disabled={!r||a.busy}>Ask</button>{chat&&<><p className="instructions">{chat.answer}</p><small>{chat.disclaimer}</small></>}</form>}
 {career&&<article className="portal-card"><h2>{career.job_title}</h2><p>{career.notice}</p>{career.actions.map((v,i)=><div key={i}><h3>{v.skill} · {v.priority}</h3><p>{v.activity}</p><small>{v.evidence_of_progress}</small></div>)}</article>}
 {recs&&<article className="portal-card"><p>{recs.disclaimer}</p><div className="job-grid">{recs.suggestions.map(v=><article className="job-card" key={v.job_id}><h3>{v.title}</h3><p>{v.company_name}</p><p>Documented coverage: {Math.round(v.documented_coverage*100)}%</p><p>{v.skills_matched.join(', ')}</p></article>)}</div>{!recs.suggestions.length&&<p>No suggestions returned.</p>}</article>}</section>
}
