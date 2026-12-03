import React, { useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import AppHeader from './components/AppHeader';
import SideNavigation from './components/SideNavigation';
import ProtectedRoute from './components/ProtectedRoute';

import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import RegisterStudentPage from './pages/RegisterStudentPage';
import RegisterRiderPage from './pages/RegisterRiderPage';
import StudentDashboard from './pages/StudentDashboard';
import RiderDashboard from './pages/RiderDashboard';
import PublicBusMapPage from './pages/PublicBusMapPage';
import BusRouteDetailsPage from './pages/BusRouteDetailsPage';
import RideSearchAndMatchesPage from './pages/RideSearchAndMatchesPage';
import RideDetailsAndTrackingPage from './pages/RideDetailsAndTrackingPage';
import RiderRoutesPage from './pages/RiderRoutesPage';
import VehicleManagementPage from './pages/VehicleManagementPage';
import ProfilePage from './pages/ProfilePage';
import RideHistoryPage from './pages/RideHistoryPage';
import NotificationsPage from './pages/NotificationsPage';
import SOSPage from './pages/SOSPage';
import ReportsPage from './pages/ReportsPage';
import AdminDashboardPage from './pages/AdminDashboardPage';
import AdminVerificationsPage from './pages/AdminVerificationsPage';
import AdminReportsPage from './pages/AdminReportsPage';

function AppShell() {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const location = useLocation();
  const isLanding = location.pathname === '/';

  return (
    <div className="min-h-screen flex flex-col bg-[#F8F7F4] text-[#18181B]">
      <AppHeader
        mobileNavOpen={mobileNavOpen}
        onToggleMobileNav={() => setMobileNavOpen((o) => !o)}
      />

      {isLanding ? (
        <>
          <div className="lg:hidden">
            <SideNavigation
              mobileOpen={mobileNavOpen}
              onCloseMobile={() => setMobileNavOpen(false)}
            />
          </div>
          <main className="flex-1">
            <LandingPage />
          </main>
        </>
      ) : (
        <div className="mx-auto flex w-full max-w-[1440px] flex-1">
          <SideNavigation
            mobileOpen={mobileNavOpen}
            onCloseMobile={() => setMobileNavOpen(false)}
          />

          <main className="min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-8">
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register/student" element={<RegisterStudentPage />} />
              <Route path="/register/rider" element={<RegisterRiderPage />} />
              <Route path="/buses" element={<PublicBusMapPage />} />
              <Route path="/buses/routes/:routeId" element={<BusRouteDetailsPage />} />
              <Route path="/rides/search" element={<RideSearchAndMatchesPage />} />

              <Route
                path="/student/dashboard"
                element={
                  <ProtectedRoute roles={['student']}>
                    <StudentDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/rider/dashboard"
                element={
                  <ProtectedRoute roles={['rider']}>
                    <RiderDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/rider/routes"
                element={
                  <ProtectedRoute roles={['rider']}>
                    <RiderRoutesPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/rider/vehicles"
                element={
                  <ProtectedRoute roles={['rider']}>
                    <VehicleManagementPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/rides/:rideId"
                element={
                  <ProtectedRoute roles={['student', 'rider', 'admin']}>
                    <RideDetailsAndTrackingPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/profile"
                element={
                  <ProtectedRoute roles={['student', 'rider', 'admin']}>
                    <ProfilePage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/history"
                element={
                  <ProtectedRoute roles={['student', 'rider', 'admin']}>
                    <RideHistoryPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/notifications"
                element={
                  <ProtectedRoute roles={['student', 'rider', 'admin']}>
                    <NotificationsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/sos"
                element={
                  <ProtectedRoute roles={['student', 'rider', 'admin']}>
                    <SOSPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/reports"
                element={
                  <ProtectedRoute roles={['student', 'rider', 'admin']}>
                    <ReportsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/dashboard"
                element={
                  <ProtectedRoute roles={['admin']}>
                    <AdminDashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/verifications"
                element={
                  <ProtectedRoute roles={['admin']}>
                    <AdminVerificationsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/reports"
                element={
                  <ProtectedRoute roles={['admin']}>
                    <AdminReportsPage />
                  </ProtectedRoute>
                }
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
        </div>
      )}
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppShell />
      </AuthProvider>
    </BrowserRouter>
  );
}
