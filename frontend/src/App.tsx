import { useState, type FormEvent } from 'react';
import { candidateLogin } from './api/client';
import CandidateRoutes from './routes/CandidateRoutes';
import CandidateLayout from './layouts/CandidateLayout';

export default function App() {
  // Temporary minimal candidate portal: token is held in memory, never localStorage.
  const [token, setToken] = useState<string | null>(null);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      const accessToken = await candidateLogin(email, password);
      setPassword('');
      setToken(accessToken);
      if (window.location.pathname !== '/candidate/interviews') {
        window.history.replaceState({}, '', '/candidate/interviews');
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Sign in failed');
    } finally { setLoading(false); }
  }

  if (!token) {
    return (
      <main className="login-page">
        <form onSubmit={e => void submit(e)} className="login-card">
          <p className="eyebrow">TalentX candidate portal</p>
          <h1>Sign in to view interviews</h1>
          <p>Use your verified candidate account to view interview invitations and attend on time.</p>
          <label htmlFor="email">Email</label>
          <input id="email" type="email" autoComplete="username" required value={email}
                 onChange={e => setEmail(e.target.value)} />
          <label htmlFor="password">Password</label>
          <input id="password" type="password" autoComplete="current-password"
                 required value={password} onChange={e => setPassword(e.target.value)} />
          {error && <p role="alert" className="error">{error}</p>}
          <button disabled={loading} type="submit">
            {loading ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
      </main>
    );
  }
  return (
    <CandidateLayout onLogout={() => setToken(null)}>
      <CandidateRoutes accessToken={token} />
    </CandidateLayout>
  );
}
