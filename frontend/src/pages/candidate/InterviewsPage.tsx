import { useCallback, useEffect, useState } from 'react';
import { interviewApi, type Interview } from '../../api/interviews.api';

interface Props { accessToken: string }

const localTime = (iso: string) =>
  new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });

function InterviewCard({ interview, token, onUpdated }: {
  interview: Interview; token: string; onUpdated: (item: Interview) => void;
}) {
  const [now, setNow] = useState(() => Date.now());
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  const scheduled = Date.parse(interview.scheduled_at);
  const deadline = Date.parse(interview.expires_at);
  const expired = now >= deadline;
  const actionable = interview.status === 'invited' && !expired && now >= scheduled;
  const secondsLeft = Math.max(0, Math.ceil((deadline - now) / 1000));
  const hours = Math.floor(secondsLeft / 3600);
  const minutes = Math.floor((secondsLeft % 3600) / 60);
  const seconds = secondsLeft % 60;
  const state = interview.status === 'invited' && expired ? 'missed' : interview.status;

  async function checkIn() {
    if (!actionable) return;
    setPending(true);
    setError('');
    try {
      onUpdated(await interviewApi.checkIn(token, interview.id));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not check in');
    } finally {
      setPending(false);
    }
  }

  const safeMeeting = (() => {
    try {
      const u = new URL(interview.meeting_url);
      return u.protocol === 'https:' || u.protocol === 'http:' ? u.href : null;
    } catch { return null; }
  })();

  return (
    <article className="interview-card">
      <div className="interview-top">
        <h2>Recruitment Interview</h2>
        <span className={'interview-status ' + state}>{state.replace('_', ' ')}</span>
      </div>
      <dl>
        <div><dt>Scheduled</dt><dd>{localTime(interview.scheduled_at)}</dd></div>
        <div><dt>Invitation sent</dt><dd>{localTime(interview.sent_at)}</dd></div>
        <div><dt>Attendance deadline</dt><dd>{localTime(interview.expires_at)}</dd></div>
      </dl>
      {state === 'invited' && (
        <p className="deadline">
          {expired ? 'Attendance window expired' :
            'Time remaining: ' + hours + 'h ' + minutes + 'm ' + seconds + 's'}
        </p>
      )}
      {interview.instructions && <p className="instructions">{interview.instructions}</p>}
      <div className="interview-actions">
        {safeMeeting && !expired && state === 'invited' && now >= scheduled && (
          <a className="action-link" href={safeMeeting} target="_blank"
             rel="noopener noreferrer">Join interview</a>
        )}
        {actionable && (
          <button type="button" onClick={() => void checkIn()} disabled={pending}>
            {pending ? 'Checking in…' : 'Confirm attendance'}
          </button>
        )}
        {state === 'invited' && now < scheduled &&
          <span>Join and check-in will be available at the scheduled time.</span>}
        {state === 'checked_in' && <span>Attendance recorded. HR will confirm completion.</span>}
        {state === 'completed' && <span>Interview completed.</span>}
        {state === 'missed' && <span>The 24-hour interview window has ended.</span>}
      </div>
      {error && <p role="alert" className="error">{error}</p>}
    </article>
  );
}

export default function InterviewsPage({ accessToken }: Props) {
  const [items, setItems] = useState<Interview[]>([]);
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async (page: number) => {
    setLoading(true);
    setError('');
    try {
      const response = await interviewApi.list(accessToken, page);
      setItems(response.interviews);
      setTotal(response.total);
      setOffset(page);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to load interviews');
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => { void load(0); }, [load]);

  const onUpdated = (result: Interview) =>
    setItems(list => list.map(item => item.id === result.id ? result : item));

  return (
    <section className="interviews-page">
      <div className="page-heading">
        <div><p className="eyebrow">TalentX candidate portal</p>
          <h1>My Interviews</h1>
          <p>Invitations sent by HR appear here and are also emailed to you.</p>
        </div>
        <button type="button" className="secondary" onClick={() => void load(offset)}
                disabled={loading}>Refresh</button>
      </div>
      {loading && <p role="status">Loading interviews…</p>}
      {error && <p role="alert" className="error">{error}</p>}
      {!loading && !error && items.length === 0 && (
        <div className="empty-state">
          <h2>No interviews scheduled</h2>
          <p>When a recruiter invites you, the interview will appear on this page.</p>
        </div>
      )}
      {!loading && <div className="interview-list">
        {items.map(item => <InterviewCard key={item.id} interview={item}
          token={accessToken} onUpdated={onUpdated} />)}
      </div>}
      <div className="pagination">
        <button type="button" className="secondary"
                disabled={offset === 0 || loading}
                onClick={() => void load(Math.max(0, offset - 20))}>Previous</button>
        <span>{total ? Math.min(offset + 1, total) + '–' +
          Math.min(offset + items.length, total) + ' of ' + total : '0 interviews'}</span>
        <button type="button" className="secondary"
                disabled={loading || offset + items.length >= total}
                onClick={() => void load(offset + 20)}>Next</button>
      </div>
    </section>
  );
}
