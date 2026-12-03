import React, { useEffect, useState } from 'react';
import { AlertTriangle, Bus, CheckCircle2, ShieldCheck, XCircle } from 'lucide-react';
import api from '../services/api';

export default function AdminVerificationsPage() {
  const [verifications, setVerifications] = useState([]);
  const [disruptions, setDisruptions] = useState([]);
  const [busRouteForm, setBusRouteForm] = useState({
    route_number: '',
    route_name: '',
    origin_name: '',
    destination_name: '',
    schedule_summary: '06:30 - 20:00 every 20 mins',
  });
  const [msg, setMsg] = useState('');

  const loadAll = () => {
    Promise.all([api.get('/api/admin/verifications'), api.get('/api/disruptions')])
      .then(([vRes, dRes]) => {
        setVerifications(vRes.data);
        setDisruptions(dRes.data);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  const decideVerification = async (id, status) => {
    await api.put(`/api/admin/verifications/${id}`, {
      status,
      reviewer_notes: status === 'approved' ? 'Identity & vehicle documents verified.' : 'Documents incomplete.',
    });
    setMsg(`Verification #${id} marked ${status}.`);
    loadAll();
  };

  const verifyDisruption = async (id, status, isActive) => {
    await api.put(`/api/disruptions/${id}/verify`, {
      verification_status: status,
      is_active: isActive,
      source_label: 'ADMIN_VERIFIED (DEMO)',
    });
    setMsg(`Disruption #${id} updated (${status}).`);
    loadAll();
  };

  const addBusRoute = async (e) => {
    e.preventDefault();
    await api.post('/api/admin/buses/routes', busRouteForm);
    setBusRouteForm({
      route_number: '',
      route_name: '',
      origin_name: '',
      destination_name: '',
      schedule_summary: '06:30 - 20:00 every 20 mins',
    });
    setMsg('Public bus route added!');
  };

  return (
    <div className="space-y-6">
      <h1 className="flex items-center gap-2 font-display text-2xl font-extrabold text-[#18181B]">
        <ShieldCheck className="h-5 w-5 text-[#0F766E]" /> Verifications, Disruptions &amp; Transit Routes
      </h1>
      {msg && (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-900">
          {msg}
        </div>
      )}

      <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
        <h2 className="font-display text-sm font-bold text-[#18181B]">Rider &amp; Vehicle Verification Queue</h2>
        <div className="mt-4 space-y-3">
          {verifications.map((v) => (
            <div key={v.id} className="flex flex-col justify-between gap-4 rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] p-4 sm:flex-row sm:items-center">
              <div className="space-y-1 text-xs">
                <div className="flex items-center gap-2">
                  <span className="font-display text-sm font-bold text-[#18181B]">{v.user?.full_name}</span>
                  <span
                    className={`rounded px-2 py-0.5 font-mono text-[10px] font-bold uppercase ${
                      v.status === 'approved'
                        ? 'bg-emerald-100 text-emerald-800'
                        : v.status === 'rejected'
                        ? 'bg-rose-100 text-rose-700'
                        : 'bg-amber-100 text-amber-900'
                    }`}
                  >
                    {v.status}
                  </span>
                </div>
                <p className="text-slate-600">
                  {v.user?.email} • License: <b>{v.rider_profile?.license_number || 'N/A'}</b>
                </p>
                {v.vehicle && (
                  <p className="text-slate-700">
                    Vehicle: <b>{v.vehicle.make_model}</b> ({v.vehicle.registration_number}) • Docs:{' '}
                    {v.vehicle.documents.map((d) => `${d.document_type.toUpperCase()}:${d.document_reference}`).join(', ') || 'None'}
                  </p>
                )}
              </div>

              {v.status === 'pending' && (
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => decideVerification(v.id, 'approved')}
                    className="inline-flex items-center gap-1 rounded-xl bg-[#0F766E] px-3.5 py-2 text-xs font-bold text-white hover:bg-[#115E59]"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                  </button>
                  <button
                    type="button"
                    onClick={() => decideVerification(v.id, 'rejected')}
                    className="inline-flex items-center gap-1 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-rose-700"
                  >
                    <XCircle className="h-3.5 w-3.5" /> Reject
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <AlertTriangle className="h-4 w-4 text-amber-600" /> Transport Disruption Governance
          </h2>
          <div className="mt-3 space-y-3 text-xs">
            {disruptions.map((d) => (
              <div key={d.id} className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] p-3">
                <div className="flex justify-between gap-2">
                  <span className="font-bold text-[#18181B]">{d.title}</span>
                  <span className="shrink-0 rounded bg-white px-2 py-0.5 font-mono text-[10px] font-bold uppercase border border-[#E6E4DD]">
                    {d.verification_status} {d.is_active ? '• ACTIVE' : ''}
                  </span>
                </div>
                <p className="mt-1 text-slate-600">{d.affected_area} — {d.description}</p>
                <div className="mt-2 flex gap-2">
                  <button
                    type="button"
                    onClick={() => verifyDisruption(d.id, 'verified', true)}
                    className="rounded-lg bg-amber-700 px-3 py-1 font-bold text-white"
                  >
                    Verify &amp; Activate
                  </button>
                  <button
                    type="button"
                    onClick={() => verifyDisruption(d.id, 'resolved', false)}
                    className="rounded-lg border border-[#E6E4DD] bg-white px-3 py-1 font-semibold text-slate-700"
                  >
                    Resolve
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        <form onSubmit={addBusRoute} className="space-y-3 rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <Bus className="h-4 w-4 text-[#0F766E]" /> Add Public Bus Route
          </h2>
          <div className="grid grid-cols-2 gap-3">
            <input
              type="text"
              required
              placeholder="Route # (e.g. 404-DEMO)"
              value={busRouteForm.route_number}
              onChange={(e) => setBusRouteForm({ ...busRouteForm, route_number: e.target.value })}
              className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
            />
            <input
              type="text"
              required
              placeholder="Origin Name"
              value={busRouteForm.origin_name}
              onChange={(e) => setBusRouteForm({ ...busRouteForm, origin_name: e.target.value })}
              className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
            />
          </div>
          <input
            type="text"
            required
            placeholder="Full Route Name"
            value={busRouteForm.route_name}
            onChange={(e) => setBusRouteForm({ ...busRouteForm, route_name: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          />
          <input
            type="text"
            required
            placeholder="Destination Name"
            value={busRouteForm.destination_name}
            onChange={(e) => setBusRouteForm({ ...busRouteForm, destination_name: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          />
          <input
            type="text"
            required
            placeholder="Schedule Summary"
            value={busRouteForm.schedule_summary}
            onChange={(e) => setBusRouteForm({ ...busRouteForm, schedule_summary: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          />
          <button type="submit" className="w-full rounded-xl bg-[#0F766E] py-2.5 text-sm font-bold text-white hover:bg-[#115E59]">
            Create Bus Route
          </button>
        </form>
      </div>
    </div>
  );
}
