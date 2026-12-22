import InterviewsPage from '../pages/candidate/InterviewsPage';

export default function CandidateRoutes({ accessToken }: { accessToken: string }) {
  return <InterviewsPage accessToken={accessToken} />;
}
