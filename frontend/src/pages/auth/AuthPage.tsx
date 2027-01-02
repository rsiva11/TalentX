import PasswordRecoveryPage from './PasswordRecoveryPage';
import OrganizationOnboardingPage from './OrganizationOnboardingPage';
import { useState, type FormEvent } from 'react';
import { signIn, type AuthenticatedSession } from '../../api/session.api';
import { registerCandidate, verifyCandidate } from '../../api/auth.api';
export default function AuthPage({onLogin}:{onLogin:(session:AuthenticatedSession)=>void}) {
 const [recovery,setRecovery]=useState(false);
 const [organization,setOrganization]=useState(false);
 const [mode,setMode]=useState<'login'|'register'|'verify'>('login');
 const [email,setEmail]=useState(''), [name,setName]=useState(''), [password,setPassword]=useState(''), [otp,setOtp]=useState('');
 const [showPassword,setShowPassword]=useState(false);
 const [busy,setBusy]=useState(false), [error,setError]=useState(''), [notice,setNotice]=useState('');
 function change(next:typeof mode){setMode(next);setError('');setNotice('');setPassword('');setOtp('');setShowPassword(false);}
 async function submit(e:FormEvent){e.preventDefault();if(busy)return;setBusy(true);setShowPassword(false);setError('');setNotice('');
 try {
  if(mode==='register'){const r=await registerCandidate(email,name,password);change('verify');setNotice(r.message);}
  else if(mode==='verify'){const r=await verifyCandidate(email,otp);change('login');setNotice(r.message);}
  else {const s=await signIn(email,password);setPassword('');onLogin(s);}
 }catch(e){setError(e instanceof Error?e.message:'Request failed.');}finally{setBusy(false);}
 }
 if(recovery)return <PasswordRecoveryPage onBack={()=>setRecovery(false)}/>;
 if(organization)return <OrganizationOnboardingPage onBack={()=>setOrganization(false)}/>;
 return <main className="login-page"><section className="auth-intro"><span className="brand">Talent<span>X</span></span><h1>Your next chapter starts here.</h1><p>One secure workspace for talent, recruitment and organization management.</p></section>
 <form className="login-card" onSubmit={e=>void submit(e)}><h2>{mode==='login'?'Welcome back':mode==='register'?'Create candidate account':'Verify your email'}</h2>
 {mode==='register'&&<><label htmlFor="name">Full name</label><input id="name" autoComplete="name" minLength={2} maxLength={120} required value={name} onChange={e=>setName(e.target.value)}/></>}
 <label htmlFor="email">Email address</label><input id="email" type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)}/>
 {mode==='verify'?<><label htmlFor="otp">Six-digit email code</label><input id="otp" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required maxLength={6} value={otp} onChange={e=>setOtp(e.target.value)}/></>:<><label htmlFor="password">Password</label><div className="password-field"><input id="password" type={showPassword?"text":"password"} autoComplete={mode==='register'?'new-password':'current-password'} minLength={mode==='register'?12:1} maxLength={1024} required value={password} onChange={e=>setPassword(e.target.value)}/><button type="button" className="password-toggle" aria-label={showPassword?'Hide password':'Show password'} aria-pressed={showPassword} aria-controls="password" disabled={busy} onClick={()=>setShowPassword(v=>!v)}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>{showPassword&&<path d="m3 3 18 18"/>}</svg></button></div>{mode==='register'&&<small>Use at least 12 characters.</small>}</>}
 {error&&<p role="alert" className="error">{error}</p>}{notice&&<p role="status">{notice}</p>}
 <button disabled={busy}>{busy?'Please wait…':mode==='login'?'Sign in':mode==='register'?'Create account':'Verify email'}</button>
 <button type="button" className="secondary" disabled={busy} onClick={()=>change(mode==='login'?'register':'login')}>{mode==='login'?'Create candidate account':'Back to sign in'}</button>
 {mode!=='verify'&&<button type="button" className="text-button" disabled={busy} onClick={()=>change('verify')}>Already have a verification code?</button>}
 {mode==='login'&&<button type="button" className="text-button" disabled={busy} onClick={()=>{setPassword('');setShowPassword(false);setRecovery(true)}}>Forgot password?</button>}
 {mode==='login'&&<button type="button" className="text-button" disabled={busy} onClick={()=>{setPassword('');setShowPassword(false);setOrganization(true)}}>Company application or staff invitation</button>}
 </form></main>
}
