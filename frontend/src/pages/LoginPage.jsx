import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Lock, Mail, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const DEMO_ACCOUNTS = [
  { label: 'Student (KL University)', email: 'ananya.student@klu.edu.in', pass: 'Student@1234', role: 'Student' },
  { label: 'Verified Bike Rider', email: 'karthik.rider@community.in', pass: 'Rider@1234', role: 'Rider' },
  { label: 'Verified Car Rider', email: 'priya.rider@community.in', pass: 'Rider@1234', role: 'Rider' },
  { label: 'Administrator', email: 'admin@smarttransport.edu.in', pass: 'Admin@1234', role: 'Admin' },
];

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await login(email, password);
      if (user.role === 'admin') navigate('/admin/dashboard');
      else if (user.role === 'rider') navigate('/rider/dashboard');
      else navigate('/student/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative flex min-h-[calc(100vh-4rem)] items-center justify-center overflow-hidden rounded-3xl bg-slate-950 p-4 sm:p-8">
      <img
        src="/hero-campus.jpg"
        alt=""
        aria-hidden="true"
        className="animate-kenburns absolute inset-0 h-full w-full object-cover opacity-55"
      />
      <div className="absolute inset-0 bg-gradient-to-br from-[#0B1312]/85 via-slate-950/65 to-[#0F2421]/85" />

      <div className="animate-fade-up relative z-10 grid w-full max-w-4xl gap-6 md:grid-cols-5">
        <div className="rounded-2xl border border-white/20 bg-white/95 p-6 shadow-panel backdrop-blur-xl md:col-span-3 sm:p-8">
          <p className="font-mono text-[10px] font-bold uppercase tracking-[0.22em] text-[#0F766E]">
            CAMPUSMOVE AI ACCESS
          </p>
          <h1 className="mt-1 font-serif text-3xl font-semibold text-[#18181B]">Sign In</h1>
          <p className="mt-1 text-xs text-slate-500">
            Access your Student Journey Hub, Rider Console, or Admin Operations.
          </p>

          {error && (
            <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-800">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Email Address</label>
              <div className="relative mt-1.5">
                <Mail className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@college.edu.in"
                  className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] py-2 pl-9 pr-3 text-sm focus:border-[#0D9488] focus:bg-white focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Password</label>
              <div className="relative mt-1.5">
                <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] py-2 pl-9 pr-3 text-sm focus:border-[#0D9488] focus:bg-white focus:outline-none"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl bg-[#0F766E] py-2.5 text-sm font-bold text-white shadow-soft transition hover:bg-[#115E59] disabled:opacity-60"
            >
              {submitting ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="mt-6 flex flex-wrap justify-between gap-2 border-t border-[#F1EFEA] pt-4 text-xs text-slate-500">
            <Link to="/register/student" className="font-semibold text-[#0F766E] hover:underline">
              Create Student Account
            </Link>
            <Link to="/register/rider" className="font-semibold text-[#0F766E] hover:underline">
              Register as Community Rider
            </Link>
          </div>
        </div>

        <div className="rounded-2xl border border-white/20 bg-[#0F1716]/80 p-6 text-white shadow-panel backdrop-blur-xl md:col-span-2">
          <div className="flex items-center gap-2 font-display text-sm font-bold text-emerald-300">
            <ShieldCheck className="h-4 w-4" /> Evaluation Demo Accounts
          </div>
          <p className="mt-1 text-xs text-white/65">
            Click any seeded account to auto-fill credentials:
          </p>
          <div className="mt-4 space-y-2.5">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                onClick={() => {
                  setEmail(acc.email);
                  setPassword(acc.pass);
                  setError('');
                }}
                className="w-full rounded-xl border border-white/15 bg-white/5 p-3 text-left transition duration-200 hover:-translate-y-0.5 hover:border-emerald-400/50 hover:bg-white/10"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white">{acc.label}</span>
                  <span className="rounded border border-emerald-400/30 bg-emerald-500/20 px-1.5 py-0.5 font-mono text-[10px] font-bold text-emerald-200">
                    {acc.role}
                  </span>
                </div>
                <p className="mt-1 truncate font-mono text-[11px] text-white/60">{acc.email}</p>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
