import CareerToolsPage from '../pages/candidate/CareerToolsPage';
import ApplicationsPage from '../pages/candidate/ApplicationsPage';
import MockInterviewPage from '../pages/candidate/MockInterviewPage';
import BuilderPage from '../pages/candidate/BuilderPage';
import SupportPage from '../pages/candidate/SupportPage';
import ResumesPage from '../pages/candidate/ResumesPage';
import InterviewsPage from '../pages/candidate/InterviewsPage';
import ProfilePage from '../pages/candidate/ProfilePage';
import DashboardPage from '../pages/candidate/DashboardPage';
import NotificationsPage from '../pages/candidate/NotificationsPage';
export default function CandidateRoutes({accessToken,path,navigate}:{accessToken:string;path:string;navigate:(path:string)=>void}){
 if(path==='/candidate/ats')return <CareerToolsPage key="ats" accessToken={accessToken} mode="ats"/>;
 if(path==='/candidate/career')return <CareerToolsPage key="career" accessToken={accessToken} mode="career"/>;
 if(path==='/candidate/recommendations')return <CareerToolsPage key="recommend" accessToken={accessToken} mode="recommend"/>;
 if(path==='/candidate/applications')return <ApplicationsPage accessToken={accessToken}/>;
 if(path==='/candidate/mock-interview')return <MockInterviewPage accessToken={accessToken}/>;
 if(path==='/candidate/builder')return <BuilderPage accessToken={accessToken}/>;
 if(path==='/candidate/support')return <SupportPage accessToken={accessToken}/>;
 if(path==='/candidate/resumes')return <ResumesPage accessToken={accessToken}/>;
 if(path==='/candidate/interviews')return <InterviewsPage accessToken={accessToken}/>;
 if(path==='/candidate/profile')return <ProfilePage accessToken={accessToken}/>;
 if(path==='/candidate/notifications')return <NotificationsPage accessToken={accessToken}/>;
 return <DashboardPage accessToken={accessToken} navigate={navigate}/>;
}
