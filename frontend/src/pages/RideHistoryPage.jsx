import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Car, History, Receipt } from 'lucide-react';
import api from '../services/api';
import EditorialPageBanner from '../components/EditorialPageBanner';
import { EmptyState, LoadingState } from '../components/StateViews';

const TABS = [
  { key: 'all', label: 'All Rides' },
  { key: 'active', label: 'Active' },
  { key: 'upcoming', label: 'Upcoming' },
  { key: 'completed', label: 'Completed' },
  { key: 'cancelled', label: 'Cancelled' },
];

export default function RideHistoryPage() {
  const [rides, setRides] = useState([]);
  const [payments, setPayments] = useState([]);
  const [tab, setTab] = useState('all');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get('/api/rides/my'), api.get('/api/rides/payments/my')])
      .then(([rRes, pRes]) => {
        setRides(rRes.data);
        setPayments(pRes.data);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const filteredRides = rides.filter((r) => {
    if (tab === 'active') return ['accepted', 'otp_verified', 'in_progress'].includes(r.status);
    if (tab === 'upcoming') return r.status === 'requested';
    if (tab === 'completed') return r.status === 'completed';
    if (tab === 'cancelled') return ['cancelled', 'rejected'].includes(r.status);
    return true;
  });

  if (loading) return <LoadingState rows={4} />;

  return (
    <div className="space-y-6">
      <EditorialPageBanner
        eyebrow="JOURNEY ARCHIVE"
        title="My Rides & Demo Receipts"
        subtitle="Track active pickups, review past journeys, and inspect simulated payment receipts."
        actions={
          <Link
            to="/reports"
            className="border border-rose-400/50 bg-rose-500/20 px-4 py-2 text-xs font-semibold text-rose-100 backdrop-blur transition hover:bg-rose-600 hover:text-white"
          >
            Report a Ride Issue →
          </Link>
        }
      />

      {/* Tabs */}
      <div className="flex flex-wrap gap-1.5 rounded-2xl border border-[#E6E4DD] bg-white p-1.5 shadow-soft">
        {TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => setTab(t.key)}
            className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold transition ${
              tab === t.key ? 'bg-[#0F766E] text-white' : 'text-slate-600 hover:bg-[#F8F7F4]'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {filteredRides.length === 0 ? (
        <EmptyState
          icon={Car}
          title="No rides in this category"
          description="Search for a community ride or switch filter tabs to view your other journeys."
          action={
            <Link
              to="/rides/search"
              className="rounded-xl bg-[#0F766E] px-4 py-2 text-xs font-bold text-white"
            >
              Find Community Ride
            </Link>
          }
        />
      ) : (
        <div className="space-y-3">
          {filteredRides.map((r) => (
            <div
              key={r.id}
              className="flex flex-col justify-between gap-3 rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft sm:flex-row sm:items-center"
            >
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-md bg-[#F1EFEA] px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-slate-700">
                    Ride #{r.id}
                  </span>
                  <span
                    className={`rounded-md px-2 py-0.5 font-mono text-[10px] font-bold uppercase ${
                      r.status === 'completed'
                        ? 'bg-emerald-50 text-emerald-800'
                        : ['accepted', 'otp_verified', 'in_progress'].includes(r.status)
                        ? 'bg-teal-50 text-[#0F766E]'
                        : r.status === 'requested'
                        ? 'bg-amber-50 text-amber-900'
                        : 'bg-rose-50 text-rose-800'
                    }`}
                  >
                    {r.status.replace('_', ' ')}
                  </span>
                </div>
                <p className="mt-1.5 font-display text-sm font-bold text-[#18181B]">
                  {r.pickup_address} → {r.drop_address}
                </p>
                <p className="mt-0.5 text-xs text-slate-500">
                  Rider: <b>{r.rider_name}</b> • Student: <b>{r.student_name}</b> • {r.vehicle_model} ({r.vehicle_registration})
                </p>
              </div>

              <div className="flex items-center gap-3">
                <span className="text-xs font-bold text-[#0F766E]">
                  {r.is_paid ? `₹${r.estimated_cost} (Demo)` : 'FREE'}
                </span>
                <Link
                  to={`/rides/${r.id}`}
                  className="inline-flex items-center gap-1 rounded-xl bg-[#18181B] px-3.5 py-2 text-xs font-bold text-white hover:bg-slate-800"
                >
                  Open <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}

      {payments.length > 0 && (
        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <Receipt className="h-4 w-4 text-[#0F766E]" /> Payment Records (Simulated Prototype Transactions)
          </h2>
          <div className="mt-3 space-y-2">
            {payments.map((p) => (
              <div
                key={p.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] p-3 text-xs"
              >
                <div>
                  <span className="font-mono font-bold text-[#18181B]">{p.transaction_ref}</span>
                  <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 font-mono text-[10px] font-bold text-amber-900">
                    DEMO TRANSACTION
                  </span>
                  <p className="mt-0.5 text-[11px] text-slate-500">{p.legal_note}</p>
                </div>
                <span className="font-mono font-bold text-[#18181B]">
                  ₹{Number(p.amount).toFixed(2)} ({p.payment_mode})
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
