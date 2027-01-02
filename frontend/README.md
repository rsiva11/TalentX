# TalentX Candidate Portal

## Phase 12 foundation
Candidate signup, OTP verification, login, basic profile onboarding/editing,
published-job search, session-only bookmarks, existing interview invitation
screen and notification inbox. No mock job records or simulated AI scores.

## Local development
Use Node.js 22 and the existing TalentX FastAPI backend.
Copy .env.example to .env and set TALENTX_BACKEND_URL to the backend origin.
Keep VITE_API_BASE_URL=/api/v1 for the development proxy.
Run npm install, npm run dev, and npm run build.
The backend requires its configured MongoDB, Redis and email delivery for OTP.

For production, serve the Vite dist directory over HTTPS with SPA fallback
and reverse-proxy /api to FastAPI. If using an absolute API URL, configure
backend CORS for the exact frontend origin. VITE_ variables are public.
Tokens are held in memory; reload or expiry requires sign-in.
Bookmarks are temporary and are cleared when leaving the dashboard.
Salary and company logos are not exposed by the published-job schema.
Profile editing currently covers headline, location, summary, bio and skills;
education, experience and picture editors remain follow-up work.
