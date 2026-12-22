import type { ReactNode } from 'react';

export default function CandidateLayout({ children, onLogout }: {
  children: ReactNode; onLogout: () => void;
}) {
  return (
    <div className="app-shell">
      <header className="site-header">
        <a href="/candidate/interviews" className="brand">TalentX</a>
        <nav aria-label="Candidate navigation">
          <a href="/candidate/interviews" aria-current="page">Interviews</a>
          <button type="button" className="secondary" onClick={onLogout}>Sign out</button>
        </nav>
      </header>
      <main>{children}</main>
    </div>
  );
}
