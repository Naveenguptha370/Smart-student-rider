import React, { Suspense, lazy, useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import AppHeader from './components/AppHeader';
import SideNavigation from './components/SideNavigation';
import ProtectedRoute from './components/ProtectedRoute';
import ErrorBoundary from './components/ErrorBoundary';
import { LoadingState } from './components/StateViews';

const LandingPage = lazy(() => import('./pages/LandingPage'));
const LoginPage = lazy(() => import('./pages/LoginPage'));
const RegisterStudentPage = lazy(() => import('./pages/RegisterStudentPage'));
const RegisterRiderPage = lazy(() => import('./pages/RegisterRiderPage'));
const StudentDashboard = lazy(() => import('./pages/StudentDashboard'));
const RiderDashboard = lazy(() => import('./pages/RiderDashboard'));
const PublicBusMapPage = lazy(() => import('./pages/PublicBusMapPage'));
const BusRouteDetailsPage = lazy(() => import('./pages/BusRouteDetailsPage'));
const RideSearchAndMatchesPage = lazy(() => import('./pages/RideSearchAndMatchesPage'));
const RideDetailsAndTrackingPage = lazy(() => import('./pages/RideDetailsAndTrackingPage'));
const RiderRoutesPage = lazy(() => import('./pages/RiderRoutesPage'));
const VehicleManagementPage = lazy(() => import('./pages/VehicleManagementPage'));
const ProfilePage = lazy(() => import('./pages/ProfilePage'));
const RideHistoryPage = lazy(() => import('./pages/RideHistoryPage'));
const NotificationsPage = lazy(() => import('./pages/NotificationsPage'));
const SOSPage = lazy(() => import('./pages/SOSPage'));
const ReportsPage = lazy(() => import('./pages/ReportsPage'));
const AdminDashboardPage = lazy(() => import('./pages/AdminDashboardPage'));
const AdminVerificationsPage = lazy(() => import('./pages/AdminVerificationsPage'));
const AdminReportsPage = lazy(() => import('./pages/AdminReportsPage'));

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
            <ErrorBoundary>
              <Suspense fallback={<div className="mx-auto max-w-5xl p-6"><LoadingState rows={4} label="Loading home view..." /></div>}>
                <LandingPage />
              </Suspense>
            </ErrorBoundary>
          </main>
        </>
      ) : (
        <div className="mx-auto flex w-full max-w-[1440px] flex-1">
          <SideNavigation
            mobileOpen={mobileNavOpen}
            onCloseMobile={() => setMobileNavOpen(false)}
          />

          <main className="min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-8">
            <ErrorBoundary>
              <Suspense fallback={<LoadingState rows={4} label="Loading page..." />}>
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
              </Suspense>
            </ErrorBoundary>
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
