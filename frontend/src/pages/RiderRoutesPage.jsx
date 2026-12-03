import React, { useEffect, useState } from 'react';
import { MapPin, Plus, Power } from 'lucide-react';
import api from '../services/api';
import { LOCATION_PRESETS } from '../constants/locations';

export default function RiderRoutesPage() {
  const [routes, setRoutes] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [form, setForm] = useState({
    vehicle_id: '',
    title: '',
    startIdx: 0,
    endIdx: 4,
    checkpointIdx: 3,
    regular_days: 'Mon,Tue,Wed,Thu,Fri',
    departure_time: '08:30',
    available_seats: 1,
    is_paid: false,
    estimated_cost: 0,
    legal_notice_accepted: true,
  });
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');

  const loadAll = () => {
    Promise.all([api.get('/api/rides/routes/my'), api.get('/api/vehicles')])
      .then(([rtRes, vRes]) => {
        setRoutes(rtRes.data);
        setVehicles(vRes.data);
        if (vRes.data.length > 0 && !form.vehicle_id) {
          setForm((prev) => ({ ...prev, vehicle_id: vRes.data[0].id }));
        }
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handlePublish = async (e) => {
    e.preventDefault();
    setError('');
    setMsg('');
    const start = LOCATION_PRESETS[form.startIdx];
    const end = LOCATION_PRESETS[form.endIdx];
    const cp = LOCATION_PRESETS[form.checkpointIdx];
    try {
      await api.post('/api/rides/routes', {
        vehicle_id: Number(form.vehicle_id),
        title: form.title || `${start.name.split(',')[0]} -> ${end.name.split(',')[0]}`,
        start_address: start.name,
        start_lat: start.lat,
        start_lng: start.lng,
        end_address: end.name,
        end_lat: end.lat,
        end_lng: end.lng,
        regular_days: form.regular_days,
        departure_time: form.departure_time,
        available_seats: Number(form.available_seats),
        is_paid: form.is_paid,
        estimated_cost: form.is_paid ? Number(form.estimated_cost) : 0,
        legal_notice_accepted: form.legal_notice_accepted,
        checkpoints: [
          {
            checkpoint_name: cp.name,
            latitude: cp.lat,
            longitude: cp.lng,
            checkpoint_order: 1,
            estimated_offset_minutes: 12,
          },
        ],
      });
      setMsg('Community route published for checkpoint matching!');
      loadAll();
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not publish route.');
    }
  };

  const toggleRoute = async (id) => {
    await api.patch(`/api/rides/routes/${id}/toggle`);
    loadAll();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-extrabold text-[#18181B]">
          Rider Route &amp; Checkpoint Management
        </h1>
        <p className="text-xs text-slate-500">
          Define regular commute corridors with intermediate checkpoints so students travelling partway can board.
        </p>
      </div>

      {msg && <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-900">{msg}</div>}
      {error && <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-800">{error}</div>}

      <div className="grid gap-6 lg:grid-cols-5">
        <form onSubmit={handlePublish} className="space-y-3 rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft lg:col-span-2">
          <h2 className="flex items-center gap-1.5 font-display text-sm font-bold text-[#18181B]">
            <Plus className="h-4 w-4 text-[#0F766E]" /> Publish Commute Corridor
          </h2>

          <select
            required
            value={form.vehicle_id}
            onChange={(e) => setForm({ ...form, vehicle_id: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          >
            {vehicles.length === 0 && <option value="">Register a vehicle first</option>}
            {vehicles.map((v) => (
              <option key={v.id} value={v.id}>{v.make_model} ({v.registration_number})</option>
            ))}
          </select>

          <input
            type="text"
            placeholder="Route Title (optional)"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          />

          <select
            value={form.startIdx}
            onChange={(e) => setForm({ ...form, startIdx: Number(e.target.value) })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs"
          >
            {LOCATION_PRESETS.map((l, i) => <option key={l.name} value={i}>Start: {l.name}</option>)}
          </select>

          <select
            value={form.checkpointIdx}
            onChange={(e) => setForm({ ...form, checkpointIdx: Number(e.target.value) })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs"
          >
            {LOCATION_PRESETS.map((l, i) => <option key={l.name} value={i}>Checkpoint: {l.name}</option>)}
          </select>

          <select
            value={form.endIdx}
            onChange={(e) => setForm({ ...form, endIdx: Number(e.target.value) })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs"
          >
            {LOCATION_PRESETS.map((l, i) => <option key={l.name} value={i}>End: {l.name}</option>)}
          </select>

          <div className="grid grid-cols-2 gap-3">
            <input
              type="time"
              value={form.departure_time}
              onChange={(e) => setForm({ ...form, departure_time: e.target.value })}
              className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
            />
            <input
              type="number"
              min={1}
              max={5}
              value={form.available_seats}
              onChange={(e) => setForm({ ...form, available_seats: e.target.value })}
              className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
            />
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={form.is_paid}
              onChange={(e) => setForm({ ...form, is_paid: e.target.checked })}
            />
            Simulated demo cost-share (subject to state transport rules)
          </label>

          {form.is_paid && (
            <input
              type="number"
              min={0}
              max={500}
              value={form.estimated_cost}
              onChange={(e) => setForm({ ...form, estimated_cost: e.target.value })}
              placeholder="Demo Fare (₹)"
              className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
            />
          )}

          <button
            type="submit"
            disabled={vehicles.length === 0}
            className="w-full rounded-xl bg-[#0F766E] py-2.5 text-sm font-bold text-white hover:bg-[#115E59] disabled:opacity-50"
          >
            Publish Route
          </button>
        </form>

        <div className="space-y-3 lg:col-span-3">
          <h2 className="font-display text-sm font-bold text-[#18181B]">Published Routes ({routes.length})</h2>
          {routes.map((rt) => (
            <div key={rt.id} className="rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span
                    className={`rounded-md px-2 py-0.5 font-mono text-[10px] font-bold uppercase ${
                      rt.is_active ? 'bg-emerald-50 text-emerald-800' : 'bg-[#F1EFEA] text-slate-600'
                    }`}
                  >
                    {rt.is_active ? 'Active' : 'Paused'}
                  </span>
                  <h3 className="mt-1.5 font-display text-sm font-bold text-[#18181B]">{rt.title}</h3>
                  <p className="text-xs text-slate-600">{rt.start_address} → {rt.end_address}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    Departs {rt.departure_time} • {rt.available_seats} seat(s) • {rt.is_paid ? `₹${rt.estimated_cost} (Demo)` : 'Free'}
                  </p>
                  {rt.checkpoints?.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {rt.checkpoints.map((cp) => (
                        <span key={cp.id} className="inline-flex items-center gap-1 rounded-md bg-[#F8F7F4] px-2 py-0.5 text-[11px] font-medium text-[#0F766E] border border-[#E6E4DD]">
                          <MapPin className="h-3 w-3" /> {cp.checkpoint_name}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => toggleRoute(rt.id)}
                  className="inline-flex items-center gap-1 rounded-xl border border-[#E6E4DD] px-3 py-1.5 text-xs font-semibold text-[#18181B] hover:bg-[#F8F7F4]"
                >
                  <Power className="h-3.5 w-3.5" /> {rt.is_active ? 'Pause' : 'Enable'}
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
