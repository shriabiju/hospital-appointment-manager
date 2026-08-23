import { BrowserRouter, Routes, Route, Navigate, Outlet } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import Navbar from './components/Navbar'
import Login from './pages/Login'
import Register from './pages/Register'
import PatientDashboard from './pages/PatientDashboard'
import DoctorSearch from './pages/DoctorSearch'
import BookingForm from './pages/BookingForm'
import SymptomForm from './pages/SymptomForm'
import ReminderList from './pages/ReminderList'
import PostVisitSummaryView from './pages/PostVisitSummaryView'
import DoctorDashboard from './pages/DoctorDashboard'
import DoctorAppointmentDetail from './pages/DoctorAppointmentDetail'
import PostVisitNotesForm from './pages/PostVisitNotesForm'
import AdminDashboard from './pages/AdminDashboard'
import DoctorManagement from './pages/DoctorManagement'
import LeaveManagement from './pages/LeaveManagement'
import CalibrationDashboard from './pages/CalibrationDashboard'

function PortalLayout() {
  return (
    <>
      <Navbar />
      <Outlet />
    </>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          <Route
            path="/patient"
            element={
              <ProtectedRoute allowedRoles={['patient']}>
                <PortalLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<PatientDashboard />} />
            <Route path="search" element={<DoctorSearch />} />
            <Route path="book/:doctorId" element={<BookingForm />} />
            <Route path="appointments/:id/symptoms" element={<SymptomForm />} />
            <Route path="appointments/:id/summary" element={<PostVisitSummaryView />} />
            <Route path="reminders" element={<ReminderList />} />
          </Route>

          <Route
            path="/doctor"
            element={
              <ProtectedRoute allowedRoles={['doctor']}>
                <PortalLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DoctorDashboard />} />
            <Route path="appointments/:id" element={<DoctorAppointmentDetail />} />
            <Route path="appointments/:id/notes" element={<PostVisitNotesForm />} />
          </Route>

          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <PortalLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<AdminDashboard />} />
            <Route path="doctors" element={<DoctorManagement />} />
            <Route path="doctors/:doctorId/leave" element={<LeaveManagement />} />
            <Route path="calibration" element={<CalibrationDashboard />} />
          </Route>

          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}