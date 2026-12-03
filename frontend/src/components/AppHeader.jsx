import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  Bell,
  Compass,
  LogOut,
  Menu,
  ShieldAlert,
  UserCircle,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

export default function AppHeader({ onToggleMobileNav, mobileNavOpen }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [unreadCount, setUnreadCount] = useState(0);
  const [activeDisruption, setActiveDisruption] = useState(null);

  useEffect(() => {
    api
      .get('/api/disruptions?active_only=true')
      .then((res) => setActiveDisruption(res.data?.[0] || null))
      .catch(() => {});

    if (!user) {
      setUnreadCount(0);
      return;
    }
    api
      .get('/api/notifications')
      .then((res) => setUnreadCount(res.data.filter((n) => !n.is_read).length))
      .catch(() => {});
  }, [user, location.pathname]);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-[#0F1716]/85 text-white backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-[1440px] items-center justify-between gap-3 px-4 sm:px-6">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onToggleMobileNav}
            className="rounded-xl p-2 text-white/80 hover:bg-white/10 lg:hidden"
            aria-label="Toggle navigation"
          >
            {mobileNavOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>

          <Link to="/" className="group flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-emerald-400/40 bg-emerald-500/20 text-emerald-300 transition duration-300 group-hover:bg-emerald-500 group-hover:text-slate-950">
              <Compass className="h-5 w-5" />
            </div>
            <div>
              <span className="font-serif block text-base font-semibold tracking-[0.08em] text-white sm:text-lg">
                CAMPUSMOVE <span className="italic text-emerald-300">AI</span>
              </span>
              <span className="hidden font-mono text-[9px] uppercase tracking-[0.24em] text-white/55 sm:block">
                Smart Student Transit
              </span>
            </div>
          </Link>
        </div>

        {/* Subtle Disruption Pill */}
        {activeDisruption && (
          <Link
            to="/rides/search?disruption=1"
            className="hidden max-w-md items-center gap-2 truncate rounded-full border border-amber-400/35 bg-amber-500/15 px-3.5 py-1.5 text-xs font-medium text-amber-200 backdrop-blur transition hover:bg-amber-500/25 md:inline-flex"
          >
            <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-300" />
            <span className="truncate">
              <b className="font-semibold text-amber-100">Disruption Mode:</b> {activeDisruption.affected_area}
            </span>
          </Link>
        )}

        {/* Right Controls */}
        <div className="flex items-center gap-2">
          {user ? (
            <>
              <Link
                to="/sos"
                className="hidden items-center gap-1.5 border border-rose-400/50 bg-rose-500/20 px-3 py-1.5 font-mono text-[11px] font-bold uppercase tracking-wider text-rose-200 transition hover:bg-rose-600 hover:text-white sm:inline-flex"
              >
                <ShieldAlert className="h-3.5 w-3.5" /> SOS
              </Link>

              <Link
                to="/notifications"
                className="relative rounded-xl border border-white/15 bg-white/5 p-2 text-white/80 transition hover:bg-white/15 hover:text-white"
                title="Notifications"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-emerald-400 px-1 text-[10px] font-bold text-slate-950">
                    {unreadCount}
                  </span>
                )}
              </Link>

              <Link
                to="/profile"
                className="flex items-center gap-2 border border-white/20 bg-white/5 px-3 py-1.5 text-xs font-medium text-white transition hover:border-white/45 hover:bg-white/15"
              >
                <UserCircle className="h-4 w-4 text-emerald-300" />
                <span className="hidden max-w-[110px] truncate sm:inline">{user.full_name}</span>
                <span className="bg-white/15 px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-wider text-emerald-200">
                  {user.role}
                </span>
              </Link>

              <button
                type="button"
                onClick={handleLogout}
                className="rounded-xl p-2 text-white/65 transition hover:bg-rose-500/20 hover:text-rose-200"
                title="Sign out"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                to="/login"
                className="px-3.5 py-2 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-white/85 transition hover:text-white"
              >
                Sign In
              </Link>
              <Link
                to="/register/student"
                className="border border-white/60 bg-white/10 px-4 py-2 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-white transition hover:bg-white hover:text-slate-950"
              >
                Get Started
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
