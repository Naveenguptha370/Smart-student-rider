import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  AlertTriangle,
  Bell,
  Bus,
  Car,
  Compass,
  Flag,
  History,
  LayoutDashboard,
  Route,
  ShieldAlert,
  ShieldCheck,
  UserCircle,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function SideNavigation({ mobileOpen, onCloseMobile }) {
  const { user } = useAuth();
  const location = useLocation();

  const items = !user
    ? [
        { to: '/', label: 'Overview', icon: Compass },
        { to: '/buses', label: 'Public Bus Map', icon: Bus },
        { to: '/rides/search', label: 'Find Ride', icon: Car },
        { to: '/login', label: 'Sign In', icon: UserCircle },
      ]
    : user.role === 'student'
    ? [
        { to: '/student/dashboard', label: 'Journey Hub', icon: Compass },
        { to: '/buses', label: 'Public Buses', icon: Bus },
        { to: '/rides/search', label: 'Find Ride', icon: Car },
        { to: '/history', label: 'My Rides', icon: History },
        { to: '/sos', label: 'Safety & SOS', icon: ShieldAlert },
        { to: '/reports', label: 'Reports', icon: Flag },
        { to: '/notifications', label: 'Notifications', icon: Bell },
        { to: '/profile', label: 'Profile', icon: UserCircle },
      ]
    : user.role === 'rider'
    ? [
        { to: '/rider/dashboard', label: 'Rider Hub', icon: LayoutDashboard },
        { to: '/rider/routes', label: 'My Routes', icon: Route },
        { to: '/rider/vehicles', label: 'Vehicles', icon: Car },
        { to: '/buses', label: 'Public Buses', icon: Bus },
        { to: '/history', label: 'Ride History', icon: History },
        { to: '/sos', label: 'Safety & SOS', icon: ShieldAlert },
        { to: '/profile', label: 'Profile', icon: UserCircle },
      ]
    : [
        { to: '/admin/dashboard', label: 'Operations', icon: LayoutDashboard },
        { to: '/admin/verifications', label: 'Verifications', icon: ShieldCheck },
        { to: '/admin/reports', label: 'Reports & SOS', icon: AlertTriangle },
        { to: '/buses', label: 'Bus Monitor', icon: Bus },
        { to: '/notifications', label: 'Alerts', icon: Bell },
        { to: '/profile', label: 'Account', icon: UserCircle },
      ];

  const renderLinks = (onClickItem) => (
    <nav className="space-y-1">
      {items.map((item) => {
        const Icon = item.icon;
        const active =
          location.pathname === item.to ||
          (item.to !== '/' && location.pathname.startsWith(item.to + '/'));
        return (
          <Link
            key={item.to}
            to={item.to}
            onClick={onClickItem}
            className={`group flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-[13px] font-medium transition duration-200 ${
              active
                ? 'border border-emerald-400/35 bg-emerald-500/20 text-white shadow-soft'
                : item.to === '/sos'
                ? 'text-rose-300 hover:bg-rose-500/15 hover:text-rose-100'
                : 'text-white/70 hover:translate-x-0.5 hover:bg-white/10 hover:text-white'
            }`}
          >
            <Icon
              className={`h-4 w-4 shrink-0 transition ${
                active ? 'text-emerald-300' : 'opacity-80 group-hover:opacity-100'
              }`}
            />
            <span className="truncate">{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );

  return (
    <>
      {/* Editorial Dark Architectural Side Rail */}
      <aside className="hidden w-60 shrink-0 border-r border-white/10 bg-[#101817] px-3.5 py-6 text-white lg:block">
        <div className="sticky top-20 space-y-6">
          <div>
            <p className="mb-2.5 px-3 font-mono text-[10px] font-semibold uppercase tracking-[0.22em] text-white/40">
              Mobility Suite
            </p>
            {renderLinks(undefined)}
          </div>

          <div className="rounded-2xl border border-white/10 bg-white/5 p-3.5 text-[11px] leading-relaxed text-white/70">
            <p className="font-mono text-[10px] font-bold uppercase tracking-wider text-emerald-300">
              Telemetry Feed
            </p>
            <p className="mt-1">
              Public transit runs in labelled <span className="font-mono font-semibold text-amber-300">SIMULATED_DEMO</span> mode unless an official GTFS-RT key is active.
            </p>
          </div>
        </div>
      </aside>

      {/* Mobile Slide-over Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-950/60 backdrop-blur-sm" onClick={onCloseMobile} />
          <div className="relative z-10 flex w-72 max-w-[82vw] flex-col border-r border-white/10 bg-[#101817] p-5 text-white shadow-panel">
            <p className="mb-4 px-2 font-serif text-lg font-semibold tracking-wider text-white">
              CAMPUSMOVE <span className="italic text-emerald-300">AI</span>
            </p>
            {renderLinks(onCloseMobile)}
          </div>
        </div>
      )}
    </>
  );
}
