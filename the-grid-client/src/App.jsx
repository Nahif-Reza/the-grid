import { Route, Routes } from 'react-router'
import Layout from './layout/Layout'
import AiCoach from './pages/account/AiCoach'
import EventRegistration from './pages/account/EventRegistration'
import MyBans from './pages/account/MyBans'
import MyEnrollments from './pages/account/MyEnrollments'
import MyInvitations from './pages/account/MyInvitations'
import MyProfile from './pages/account/MyProfile'
import MyRegistrations from './pages/account/MyRegistrations'
import Notifications from './pages/account/Notifications'
import PaymentResult from './pages/account/PaymentResult'
import AnnouncementForm from './pages/manage/AnnouncementForm'
import AuditLog from './pages/manage/AuditLog'
import Bans from './pages/manage/Bans'
import ClubPages from './pages/manage/ClubPages'
import ContestForm from './pages/manage/ContestForm'
import Emails from './pages/manage/Emails'
import EventRegistrations from './pages/manage/EventRegistrations'
import FormBuilder from './pages/manage/FormBuilder'
import Manage from './pages/manage/Manage'
import People from './pages/manage/People'
import Scopes from './pages/manage/Scopes'
import Semesters from './pages/manage/Semesters'
import SeminarForm from './pages/manage/SeminarForm'
import SessionForm from './pages/manage/SessionForm'
import SessionMaterials from './pages/manage/SessionMaterials'
import SessionMembers from './pages/manage/SessionMembers'
import Trainers from './pages/manage/Trainers'
import Announcement from './pages/public/Announcement'
import Announcements from './pages/public/Announcements'
import Contest from './pages/public/Contest'
import Contests from './pages/public/Contests'
import HallOfFame from './pages/public/HallOfFame'
import HallOfShame from './pages/public/HallOfShame'
import History from './pages/public/History'
import Home from './pages/public/Home'
import NotFound from './pages/public/NotFound'
import Rankings from './pages/public/Rankings'
import Register from './pages/public/Register'
import Seminar from './pages/public/Seminar'
import Seminars from './pages/public/Seminars'
import Session from './pages/public/Session'
import Sessions from './pages/public/Sessions'
import SignIn from './pages/public/SignIn'
import UserProfile from './pages/public/UserProfile'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="/sign-in" element={<SignIn />} />
        <Route path="/register" element={<Register />} />
        <Route path="/announcements" element={<Announcements />} />
        <Route path="/announcements/:id" element={<Announcement />} />
        <Route path="/contests" element={<Contests />} />
        <Route path="/contests/:id" element={<Contest />} />
        <Route path="/seminars" element={<Seminars />} />
        <Route path="/seminars/:id" element={<Seminar />} />
        <Route path="/sessions" element={<Sessions />} />
        <Route path="/sessions/:id" element={<Session />} />
        <Route path="/rankings" element={<Rankings />} />
        <Route path="/rankings/:year/:month" element={<Rankings />} />
        <Route path="/hall-of-fame" element={<HallOfFame />} />
        <Route path="/hall-of-shame" element={<HallOfShame />} />
        <Route path="/history" element={<History />} />
        <Route path="/users/:id" element={<UserProfile />} />

        <Route path="/contests/:id/register" element={<EventRegistration item="contests" />} />
        <Route path="/seminars/:id/register" element={<EventRegistration item="seminars" />} />
        <Route path="/payments/success" element={<PaymentResult result="success" />} />
        <Route path="/payments/fail" element={<PaymentResult result="fail" />} />
        <Route path="/payments/cancel" element={<PaymentResult result="cancel" />} />
        <Route path="/me" element={<MyProfile />} />
        <Route path="/me/registrations" element={<MyRegistrations />} />
        <Route path="/me/enrollments" element={<MyEnrollments />} />
        <Route path="/me/notifications" element={<Notifications />} />
        <Route path="/me/trainer-invitations" element={<MyInvitations />} />
        <Route path="/me/bans" element={<MyBans />} />
        <Route path="/me/ai" element={<AiCoach />} />

        <Route path="/manage" element={<Manage />} />
        <Route path="/manage/contests/new" element={<ContestForm />} />
        <Route path="/manage/contests/:id" element={<ContestForm />} />
        <Route path="/manage/seminars/new" element={<SeminarForm />} />
        <Route path="/manage/seminars/:id" element={<SeminarForm />} />
        <Route path="/manage/sessions/new" element={<SessionForm />} />
        <Route path="/manage/sessions/:id" element={<SessionForm />} />
        <Route path="/manage/contests/:id/form" element={<FormBuilder item="contests" />} />
        <Route path="/manage/contests/:id/registrations" element={<EventRegistrations item="contests" />} />
        <Route path="/manage/seminars/:id/form" element={<FormBuilder item="seminars" />} />
        <Route path="/manage/seminars/:id/registrations" element={<EventRegistrations item="seminars" />} />
        <Route path="/manage/sessions/:id/members" element={<SessionMembers />} />
        <Route path="/manage/sessions/:id/materials" element={<SessionMaterials />} />
        <Route path="/manage/semesters" element={<Semesters />} />
        <Route path="/manage/announcements/new" element={<AnnouncementForm />} />
        <Route path="/manage/emails" element={<Emails />} />
        <Route path="/manage/emails/:id" element={<Emails />} />
        <Route path="/manage/people" element={<People />} />
        <Route path="/manage/trainers" element={<Trainers />} />
        <Route path="/manage/scopes" element={<Scopes />} />
        <Route path="/manage/bans" element={<Bans />} />
        <Route path="/manage/club" element={<ClubPages />} />
        <Route path="/manage/audit-log" element={<AuditLog />} />

        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
