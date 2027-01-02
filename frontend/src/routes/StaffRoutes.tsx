import {useState} from 'react';
import type {Workspace} from '../config/roles';
import StaffLayout from '../layouts/StaffLayout';
import RecruitmentPage from '../pages/staff/RecruitmentPage';
import CompanyPage from '../pages/staff/CompanyPage';
import PlatformPage from '../pages/staff/PlatformPage';
import SupportQueuePage from '../pages/staff/SupportQueuePage';
import InterviewManagementPage from '../pages/staff/InterviewManagementPage';
import HiringPage from '../pages/staff/HiringPage';
import EmailManagementPage from '../pages/staff/EmailManagementPage';
import AssessmentManagementPage from '../pages/staff/AssessmentManagementPage';
import EvidencePage from '../pages/staff/EvidencePage';
import RecruitmentDashboard from '../pages/staff/RecruitmentDashboard';
import ApplicationReviewPage from '../pages/staff/ApplicationReviewPage';
import PlatformDashboard from '../pages/staff/PlatformDashboard';
import PlatformOperationsPage from '../pages/staff/PlatformOperationsPage';
import WorkforcePage from '../pages/staff/WorkforcePage';
import OrganizationAuditPage from '../pages/staff/OrganizationAuditPage';
import RuntimeMonitoringPage from '../pages/staff/RuntimeMonitoringPage';
import JobDescriptionPage from '../pages/staff/JobDescriptionPage';
import DepartmentsPage from '../pages/staff/DepartmentsPage';
import DirectoryPage from '../pages/staff/DirectoryPage';
import TelemetryHistoryPage from '../pages/staff/TelemetryHistoryPage';
const config={hr:{title:'HR workspace',sections:['Dashboard','Jobs','AI job description','Applications','Assessments','Interviews','Evidence','Hiring','Emails','Support']},company:{title:'Company administration',sections:['Dashboard','Company profile','HR invitations','Workforce','Departments','Organization audit','Jobs','Applications','Interviews','Hiring','Emails','Support']},admin:{title:'TalentX administration',sections:['Dashboard','Company approvals','Company directory','User directory','Company invitations','Supporter invitations','Models','Inference diagnostics','Runtime monitoring','Telemetry history','Knowledge','Security audit','Support']},supporter:{title:'Support workspace',sections:['Support']}};
export default function StaffRoutes({workspace,token,email,onLogout,onSwitch}:{workspace:Workspace;token:string;email:string;onLogout:()=>void;onSwitch?:()=>void}){
 const role=workspace.portal==='candidate'?'supporter':workspace.portal;
 const settings=config[role];const [section,setSection]=useState(settings.sections[0]);
 return <StaffLayout title={settings.title} email={email} sections={settings.sections} section={section} setSection={setSection} onLogout={onLogout} onSwitch={onSwitch}>
 {workspace.tenant&&role==='hr'&&section==='AI job description'?<JobDescriptionPage token={token} tenant={workspace.tenant}/>:workspace.tenant&&role==='company'&&section==='Departments'?<DepartmentsPage token={token} tenant={workspace.tenant}/>:workspace.tenant&&role==='company'&&section==='Workforce'?<WorkforcePage token={token} tenant={workspace.tenant}/>:workspace.tenant&&role==='company'&&section==='Organization audit'?<OrganizationAuditPage token={token} tenant={workspace.tenant}/>:workspace.tenant&&(role==='hr'||role==='company')&&section==='Dashboard'?<RecruitmentDashboard key={section} token={token} tenant={workspace.tenant} onNavigate={setSection}/>:workspace.tenant&&(role==='hr'||role==='company')&&section==='Applications'?<ApplicationReviewPage key={section} token={token} tenant={workspace.tenant} canWrite={role==='hr'}/>:workspace.tenant&&(role==='hr'||role==='company')&&section==='Interviews'?<InterviewManagementPage key={section} token={token} tenant={workspace.tenant} canWrite={role==='hr'}/>:workspace.tenant&&(role==='hr'||role==='company')&&section==='Hiring'?<HiringPage key={section} token={token} tenant={workspace.tenant} role={role}/>:workspace.tenant&&(role==='hr'||role==='company')&&section==='Emails'?<EmailManagementPage key={section} token={token} tenant={workspace.tenant} role={role}/>:workspace.tenant&&role==='hr'&&section==='Assessments'?<AssessmentManagementPage key={section} token={token} tenant={workspace.tenant}/>:workspace.tenant&&role==='hr'&&section==='Evidence'?<EvidencePage key={section} token={token} tenant={workspace.tenant}/>:section==='Support'?<SupportQueuePage key={section} token={token} tenant={workspace.tenant} role={role}/>:role==='admin'&&(section==='Company directory'||section==='User directory')?<DirectoryPage key={section} token={token} kind={section==='Company directory'?'companies':'users'}/>:role==='admin'&&section==='Telemetry history'?<TelemetryHistoryPage token={token}/>:role==='admin'&&section==='Runtime monitoring'?<RuntimeMonitoringPage token={token}/>:role==='admin'&&section==='Dashboard'?<PlatformDashboard token={token} onNavigate={setSection}/>:role==='admin'&&['Company invitations','Supporter invitations','Inference diagnostics','Knowledge'].includes(section)?<PlatformOperationsPage key={section} token={token} section={section}/>:role==='admin'?<PlatformPage key={section} token={token} section={section}/>:workspace.tenant&&(section==='Jobs'||section==='Applications')?<RecruitmentPage key={section} token={token} tenant={workspace.tenant} section={section}/>:workspace.tenant&&role==='company'?<CompanyPage key={section} token={token} tenant={workspace.tenant} section={section}/>:<p>No authorized workspace.</p>}
 </StaffLayout>
}
