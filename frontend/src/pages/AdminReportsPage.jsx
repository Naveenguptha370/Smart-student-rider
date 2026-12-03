import React, { useEffect, useState } from 'react';
import { AlertTriangle, ShieldAlert } from 'lucide-react';
import api from '../services/api';

export default function AdminReportsPage() {
  const [reports, setReports] = useState([]);
  const [sosList, setSosList] = useState([]);

  const loadAll = () => {
    Promise.all([api.get('/api/admin/reports'), api.get('/api/admin/sos')])
      .then(([rRes, sRes]) => {
        setReports(rRes.data);
        setSosList(sRes.data);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  const resolveReport = async (id, status_val) => {
    await api.put(`/api/admin/reports/${id}`, null, {
      params: { status_val, admin_notes: `Marked ${status_val} by administrator.` },
    });
    loadAll();
  };

  const resolveSOS = async (id, escalation_status) => {
    await api.put(`/api/admin/sos/${id}`, null, { params: { escalation_status } });
    loadAll();
  };

  return (
    <div className="space-y-6">
      <h1 className="font-display text-2xl font-extrabold text-[#18181B]">
        Safety Complaints &amp; SOS Incident Monitor
      </h1>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-rose-200 bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-rose-900">
            <ShieldAlert className="h-4 w-4 text-rose-600" /> Emergency SOS Incidents ({sosList.length})
          </h2>
          <div className="mt-4 space-y-3 text-xs">
            {sosList.length === 0 && <p className="text-slate-500">No SOS incidents recorded.</p>}
            {sosList.map((s) => (
              <div key={s.id} className="rounded-xl border border-rose-200 bg-rose-50/40 p-3">
                <div className="flex justify-between">
                  <span className="font-mono font-bold text-[#18181B]">SOS #{s.id} (User #{s.user_id})</span>
                  <span className="rounded bg-rose-100 px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-rose-800">
                    {s.escalation_status}
                  </span>
                </div>
                <p className="mt-1 text-slate-700">{s.message}</p>
                {s.latitude && (
                  <p className="mt-1 font-mono text-[11px] text-slate-500">
                    GPS: {s.latitude}, {s.longitude}
                  </p>
                )}
                {s.escalation_status !== 'resolved' && (
                  <div className="mt-2 flex gap-2">
                    <button
                      type="button"
                      onClick={() => resolveSOS(s.id, 'acknowledged')}
                      className="rounded-lg bg-amber-700 px-2.5 py-1 font-bold text-white"
                    >
                      Acknowledge
                    </button>
                    <button
                      type="button"
                      onClick={() => resolveSOS(s.id, 'resolved')}
                      className="rounded-lg bg-[#0F766E] px-2.5 py-1 font-bold text-white"
                    >
                      Mark Resolved
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <AlertTriangle className="h-4 w-4 text-amber-600" /> User Complaints &amp; Reports ({reports.length})
          </h2>
          <div className="mt-4 space-y-3 text-xs">
            {reports.length === 0 && <p className="text-slate-500">No reports filed.</p>}
            {reports.map((r) => (
              <div key={r.id} className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] p-3">
                <div className="flex justify-between">
                  <span className="font-mono font-bold uppercase text-[#18181B]">#{r.id} • {r.category}</span>
                  <span className="rounded bg-white px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-slate-700 border border-[#E6E4DD]">
                    {r.status}
                  </span>
                </div>
                <p className="mt-1 text-slate-600">{r.description}</p>
                {r.status !== 'resolved' && (
                  <div className="mt-2 flex gap-2">
                    <button
                      type="button"
                      onClick={() => resolveReport(r.id, 'investigating')}
                      className="rounded-lg bg-[#18181B] px-2.5 py-1 font-bold text-white"
                    >
                      Investigate
                    </button>
                    <button
                      type="button"
                      onClick={() => resolveReport(r.id, 'resolved')}
                      className="rounded-lg bg-[#0F766E] px-2.5 py-1 font-bold text-white"
                    >
                      Resolve
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
