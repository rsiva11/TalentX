import {useEffect,useState,type FormEvent} from 'react';
import {ApiError,type Profile} from '../../api/client';
import {getProfile,saveProfile} from '../../api/users.api';
const blank:Profile={headline:'',summary:'',bio:'',location:'',open_to_work:true,skills:[]};
export default function ProfilePage({accessToken}:{accessToken:string}){
 const [profile,setProfile]=useState<Profile>(blank),[skills,setSkills]=useState(''),[create,setCreate]=useState(false),[ready,setReady]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState(''),[retry,setRetry]=useState(0);
 useEffect(()=>{const c=new AbortController();setReady(false);setError('');getProfile(accessToken,c.signal).then(p=>{if(c.signal.aborted)return;setProfile({headline:p.headline,summary:p.summary,bio:p.bio,location:p.location,open_to_work:p.open_to_work,skills:p.skills});setSkills(p.skills.join(', '));setCreate(false);setReady(true);}).catch(e=>{if(c.signal.aborted)return;if(e instanceof ApiError&&e.status===404){setCreate(true);setReady(true);}else setError(e instanceof Error?e.message:'Profile unavailable');});return()=>c.abort();},[accessToken,retry]);
 async function submit(e:FormEvent){e.preventDefault();if(busy)return;setBusy(true);setError('');setNotice('');try{const values=skills.split(',').map(s=>s.trim()).filter(Boolean);const unique=[...new Map(values.map(s=>[s.toLowerCase(),s])).values()];if(unique.length>50||unique.some(s=>s.length>80))throw new Error('Enter at most 50 skills, each up to 80 characters.');await saveProfile(accessToken,{...profile,skills:unique},create);setCreate(false);setNotice('Profile saved.');}catch(e){setError(e instanceof Error?e.message:'Save failed');}finally{setBusy(false);}}
 return <section><div className="page-heading"><div><p className="eyebrow">Your workspace</p><h1>My profile</h1><p>Build a profile that represents your experience and interests.</p></div></div>
 {error&&<p className="error" role="alert">{error}</p>}{!ready?(error?<button onClick={()=>setRetry(n=>n+1)}>Retry</button>:<p role="status">Loading profile…</p>):<form className="portal-card profile-form" onSubmit={e=>void submit(e)}>
 <h2>{create?'Complete your onboarding':'Edit profile'}</h2>
 <label>Professional headline<input maxLength={160} value={profile.headline} onChange={e=>setProfile(p=>({...p,headline:e.target.value}))}/></label>
 <label>Location<input maxLength={160} value={profile.location} onChange={e=>setProfile(p=>({...p,location:e.target.value}))}/></label>
 <label>Skills (comma separated)<input value={skills} onChange={e=>setSkills(e.target.value)}/></label>
 <label>Summary<textarea maxLength={4000} rows={5} value={profile.summary} onChange={e=>setProfile(p=>({...p,summary:e.target.value}))}/></label>
 <label>Bio<textarea maxLength={2000} rows={3} value={profile.bio} onChange={e=>setProfile(p=>({...p,bio:e.target.value}))}/></label>
 <label className="check-label"><input type="checkbox" checked={profile.open_to_work} onChange={e=>setProfile(p=>({...p,open_to_work:e.target.checked}))}/> Open to work</label>
 {notice&&<p role="status">{notice}</p>}<button disabled={busy}>{busy?'Saving…':'Save profile'}</button></form>}</section>
}
