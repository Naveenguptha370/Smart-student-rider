import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BadgeCheck, Car, CheckCircle2, Clock, Power, Route, Star, Wallet } from 'lucide-react';
import api from '../services/api';
import EditorialPageBanner from '../components/EditorialPageBanner';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

export default function RiderDashboard() {
  const [profile, setProfile] = useState(null);
  const [rides, setRides] = useState([]);
  const [routes, setRoutes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = () => {
    Promise.all([api.get('/api/riders/profile'), api.get('/api/rides/my'), api.get('/api/rides/routes/my')])
      .then(([pRes, rRes, rtRes]) => {
        setProfile(pRes.data);
        setRides(rRes.data);
        setRoutes(rtRes.data);
      })
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load rider dashboard.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const toggleAvailability = async () => {
    setError('');
    try {
      const res = await api.post('/api/riders/availability', { is_available: !profile.is_available });
      setProfile(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not toggle availability.');
    }
  };

  const quickAccept = async (rideId) => {
    try {
      await api.post(`/api/rides/${rideId}/accept`);
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to accept ride.');
    }
  };

  if (loading) return <LoadingState rows={3} />;

  const pendingRequests = rides.filter((r) => r.status === 'requested');
  const activeRides = rides.filter((r) => ['accepted', 'otp_verified', 'in_progress'].includes(r.status));

  return (
    <div className="space-y-6">
      <EditorialPageBanner
        eyebrow="COMMUNITY RIDER CONSOLE"
        title="Community Rider Hub"
        subtitle="Manage availability, published corridor checkpoints, and incoming student requests."
        badge={
          <span
            className={`rounded-full px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase ${
              profile?.verification_status === 'approved'
                ? 'border border-emerald-400/40 bg-emerald-500/20 text-emerald-200'
                : 'border border-amber-400/40 bg-amber-500/20 text-amber-200'
            }`}
          >
            {profile?.verification_status || 'pending'}
          </span>
        }
        actions={
          <>
            <button
              type="button"
              onClick={toggleAvailability}
              className={`inline-flex items-center gap-1.5 px-4 py-2 text-xs font-bold backdrop-blur transition ${
                profile?.is_available
                  ? 'border border-emerald-400/60 bg-emerald-500/25 text-emerald-100 hover:bg-emerald-500 hover:text-slate-950'
                  : 'border border-white/35 bg-white/10 text-white hover:bg-white hover:text-slate-950'
              }`}
            >
              <Power className="h-3.5 w-3.5" />
              {profile?.is_available ? 'Online for Rides' : 'Offline (Go Online)'}
            </button>
            <Link
              to="/rider/routes"
              className="inline-flex items-center gap-1.5 border border-white/35 bg-white/10 px-4 py-2 text-xs font-bold text-white backdrop-blur transition hover:bg-white hover:text-slate-950"
            >
              <Route className="h-3.5 w-3.5" /> My Routes
            </Link>
            <Link
              to="/rider/vehicles"
              className="inline-flex items-center gap-1.5 border border-white/35 bg-white/10 px-4 py-2 text-xs font-bold text-white backdrop-blur transition hover:bg-white hover:text-slate-950"
            >
              <Car className="h-3.5 w-3.5" /> Vehicles
            </Link>
          </>
        }
      />

      {error && <ErrorState message={error} />}

      {profile?.verification_status !== 'approved' && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
          Your account status is <b>{profile?.verification_status}</b>. Register your vehicle &amp; documents under{' '}
          <Link to="/rider/vehicles" className="font-bold underline">Vehicles</Link> for admin verification.
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-4">
        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft">
          <p className="text-[11px] font-semibold uppercase text-slate-400">Rider Rating</p>
          <p className="mt-1 flex items-center gap-1.5 font-display text-2xl font-extrabold text-[#18181B]">
            <Star className="h-5 w-5 fill-amber-400 text-amber-400" /> {profile?.average_rating ?? 5.0}
          </p>
        </div>
        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft">
          <p className="text-[11px] font-semibold uppercase text-slate-400">Completed Rides</p>
          <p className="mt-1 flex items-center gap-1.5 font-display text-2xl font-extrabold text-[#18181B]">
            <CheckCircle2 className="h-5 w-5 text-[#0F766E]" /> {profile?.total_completed_rides ?? 0}
          </p>
        </div>
        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft">
          <p className="text-[11px] font-semibold uppercase text-slate-400">Published Routes</p>
          <p className="mt-1 flex items-center gap-1.5 font-display text-2xl font-extrabold text-[#18181B]">
            <BadgeCheck className="h-5 w-5 text-[#0F766E]" /> {routes.length}
          </p>
        </div>
        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft">
          <p className="text-[11px] font-semibold uppercase text-slate-400">Demo Cost-Share Tally</p>
          <p className="mt-1 flex items-center gap-1.5 font-display text-2xl font-extrabold text-[#18181B]">
            <Wallet className="h-5 w-5 text-slate-600" /> ₹{Number(profile?.simulated_earnings || 0).toFixed(0)}
          </p>
          <span className="text-[10px] text-slate-400">Simulated prototype ledger</span>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <Clock className="h-4 w-4 text-amber-600" /> Pending Requests ({pendingRequests.length})
          </h2>
          <div className="mt-3 space-y-3">
            {pendingRequests.length === 0 ? (
              <EmptyState title="No pending ride requests" description="Requests from matched students will appear here." />
            ) : (
              pendingRequests.map((r) => (
                <div key={r.id} className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] p-4 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-display text-sm font-bold text-[#18181B]">{r.student_name}</span>
                    <span className="rounded bg-[#0F766E] px-2 py-0.5 font-mono text-[10px] font-bold text-white">
                      Match {r.matching_score}%
                    </span>
                  </div>
                  <p className="mt-1 text-slate-600">{r.pickup_address} → {r.drop_address}</p>
                  <div className="mt-3 flex gap-2">
                    <button
                      type="button"
                      onClick={() => quickAccept(r.id)}
                      className="rounded-xl bg-[#0F766E] px-3.5 py-1.5 font-bold text-white hover:bg-[#115E59]"
                    >
                      Accept &amp; Generate OTP
                    </button>
                    <Link
                      to={`/rides/${r.id}`}
                      className="rounded-xl border border-[#E6E4DD] bg-white px-3.5 py-1.5 font-semibold text-[#18181B]"
                    >
                      Inspect
                    </Link>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="font-display text-sm font-bold text-[#18181B]">
            Active Accepted / In-Progress ({activeRides.length})
          </h2>
          <div className="mt-3 space-y-3">
            {activeRides.length === 0 ? (
              <EmptyState title="No active rides" description="Accepted rides appear here for OTP verification and live GPS sharing." />
            ) : (
              activeRides.map((r) => (
                <div key={r.id} className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-display text-sm font-bold text-[#18181B]">
                      Ride #{r.id} • {r.student_name}
                    </span>
                    <span className="rounded bg-emerald-700 px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-white">
                      {r.status.replace('_', ' ')}
                    </span>
                  </div>
                  <p className="mt-1 text-slate-600">{r.pickup_address} → {r.drop_address}</p>
                  <Link
                    to={`/rides/${r.id}`}
                    className="mt-3 inline-block rounded-xl bg-[#18181B] px-3.5 py-1.5 font-bold text-white"
                  >
                    Open OTP &amp; GPS Console →
                  </Link>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
