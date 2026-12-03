import React, { useEffect, useState } from 'react';
import { Flag } from 'lucide-react';
import api from '../services/api';
import { EmptyState } from '../components/StateViews';

export default function ReportsPage() {
  const [reports, setReports] = useState([]);
  const [form, setForm] = useState({ category: 'safety', ride_id: '', description: '' });
  const [msg, setMsg] = useState('');

  const loadReports = () => {
    api.get('/api/safety/reports/my').then((res) => setReports(res.data)).catch(() => {});
  };

  useEffect(() => {
    loadReports();
  }, []);

  const submitReport = async (e) => {
    e.preventDefault();
    await api.post('/api/safety/report', {
      category: form.category,
      ride_id: form.ride_id ? Number(form.ride_id) : null,
      description: form.description,
    });
    setForm({ category: 'safety', ride_id: '', description: '' });
    setMsg('Report submitted to platform administrators.');
    loadReports();
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <h1 className="flex items-center gap-2 font-display text-2xl font-extrabold text-[#18181B]">
        <Flag className="h-5 w-5 text-rose-600" /> Safety Reports &amp; Complaints
      </h1>
      {msg && (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-900">
          {msg}
        </div>
      )}

      <div className="grid gap-6 md:grid-cols-2">
        <form onSubmit={submitReport} className="space-y-3 rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="font-display text-sm font-bold text-[#18181B]">File a Complaint or Suspicious Activity</h2>
          <select
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          >
            <option value="safety">Safety Concern</option>
            <option value="behavior">Misbehavior</option>
            <option value="vehicle_mismatch">Vehicle Mismatch</option>
            <option value="suspicious_activity">Suspicious Activity</option>
            <option value="pricing">Fare / Pricing Issue</option>
            <option value="other">Other</option>
          </select>
          <input
            type="number"
            placeholder="Related Ride ID (optional)"
            value={form.ride_id}
            onChange={(e) => setForm({ ...form, ride_id: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          />
          <textarea
            required
            rows={4}
            placeholder="Describe what happened..."
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          />
          <button type="submit" className="w-full rounded-xl bg-rose-600 py-2.5 text-sm font-bold text-white hover:bg-rose-700">
            Submit Report
          </button>
        </form>

        <div className="space-y-3 rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="font-display text-sm font-bold text-[#18181B]">Your Submitted Reports ({reports.length})</h2>
          {reports.length === 0 ? (
            <EmptyState icon={Flag} title="No reports filed" description="Any safety or ride complaints you submit will be tracked here." />
          ) : (
            reports.map((r) => (
              <div key={r.id} className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] p-3 text-xs">
                <div className="flex justify-between">
                  <span className="font-mono font-bold uppercase text-[#18181B]">{r.category}</span>
                  <span className="rounded bg-white px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-slate-700 border border-[#E6E4DD]">
                    {r.status}
                  </span>
                </div>
                <p className="mt-1 text-slate-600">{r.description}</p>
                {r.admin_notes && <p className="mt-1 font-semibold text-[#0F766E]">Admin Note: {r.admin_notes}</p>}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
