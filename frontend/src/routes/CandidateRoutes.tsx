import ResumesPage from '../pages/candidate/ResumesPage';
import InterviewsPage from '../pages/candidate/InterviewsPage';
import ProfilePage from '../pages/candidate/ProfilePage';
import DashboardPage from '../pages/candidate/DashboardPage';
import NotificationsPage from '../pages/candidate/NotificationsPage';
export default function CandidateRoutes({accessToken,path,navigate}:{accessToken:string;path:string;navigate:(path:string)=>void}){
 if(path==='/candidate/resumes')return <ResumesPage accessToken={accessToken}/>;
 if(path==='/candidate/interviews')return <InterviewsPage accessToken={accessToken}/>;
 if(path==='/candidate/profile')return <ProfilePage accessToken={accessToken}/>;
 if(path==='/candidate/notifications')return <NotificationsPage accessToken={accessToken}/>;
 return <DashboardPage accessToken={accessToken} navigate={navigate}/>;
}
