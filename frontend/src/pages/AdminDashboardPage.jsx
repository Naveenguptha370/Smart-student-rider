import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, Brain, Bus, ShieldCheck, Users } from 'lucide-react';
import api from '../services/api';
import EditorialPageBanner from '../components/EditorialPageBanner';

export default function AdminDashboardPage() {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [buses, setBuses] = useState([]);
  const [rides, setRides] = useState([]);
  const [logs, setLogs] = useState([]);
  const [aiQuery, setAiQuery] = useState({
    day_of_week: 1,
    hour_of_day: 8,
    is_college_day: true,
    bus_disruption_active: true,
    bus_frequency_minutes: 20,
  });
  const [aiResult, setAiResult] = useState(null);

  const loadDashboard = () => {
    Promise.all([
      api.get('/api/admin/dashboard'),
      api.get('/api/admin/users'),
      api.get('/api/vehicles'),
      api.get('/api/buses'),
      api.get('/api/admin/rides'),
      api.get('/api/admin/logs'),
    ])
      .then(([dRes, uRes, vRes, bRes, rRes, lRes]) => {
        setStats(dRes.data);
        setUsers(uRes.data);
        setVehicles(vRes.data);
        setBuses(bRes.data);
        setRides(rRes.data);
        setLogs(lRes.data);
      })
      .catch(() => {});
  };

  const runForecast = (query = aiQuery) => {
    api
      .post('/api/ai/predict-demand', {
        ...query,
        day_of_week: Number(query.day_of_week),
        hour_of_day: Number(query.hour_of_day),
        bus_frequency_minutes: Number(query.bus_frequency_minutes),
      })
      .then((res) => setAiResult(res.data))
      .catch(() => {});
  };

  useEffect(() => {
    loadDashboard();
    runForecast();
  }, []);

  const toggleSuspend = async (u) => {
    await api.put(`/api/admin/users/${u.id}/status`, {
      is_suspended: !u.is_suspended,
      reason: u.is_suspended ? 'Reinstated by admin' : 'Suspended by admin',
    });
    loadDashboard();
  };

  const verifiedVehiclesCount = vehicles.filter((v) => v.is_verified).length;

  return (
    <div className="space-y-6">
      <EditorialPageBanner
        eyebrow="PLATFORM GOVERNANCE"
        title="Administrator Operations Console"
        subtitle="Live SQL Server metrics, bus telemetry freshness, rider/vehicle verifications, and audit trails."
        actions={
          <>
            <Link
              to="/admin/verifications"
              className="inline-flex items-center gap-1.5 border border-white/35 bg-white/10 px-4 py-2 text-xs font-bold text-white backdrop-blur transition hover:bg-white hover:text-slate-950"
            >
              <ShieldCheck className="h-4 w-4" /> Verifications &amp; Disruptions
            </Link>
            <Link
              to="/admin/reports"
              className="inline-flex items-center gap-1.5 border border-rose-400/50 bg-rose-500/25 px-4 py-2 text-xs font-bold text-rose-100 backdrop-blur transition hover:bg-rose-600 hover:text-white"
            >
              Reports &amp; SOS
            </Link>
          </>
        }
      />

      {stats && (
        <div className="grid gap-3 sm:grid-cols-4 lg:grid-cols-8">
          {[
            ['Students', stats.total_students, 'text-[#18181B]'],
            ['Riders', stats.total_riders, 'text-[#18181B]'],
            ['Verified Veh.', verifiedVehiclesCount, 'text-[#0F766E]'],
            ['Active Rides', stats.active_rides, 'text-[#0F766E]'],
            ['Bus Routes', stats.bus_routes_count, 'text-[#18181B]'],
            ['Disruptions', stats.active_disruptions, 'text-amber-700'],
            ['Open Reports', stats.open_reports, 'text-rose-700'],
            ['Active SOS', stats.active_sos, 'text-rose-700'],
          ].map(([label, val, cls]) => (
            <div key={label} className="rounded-2xl border border-[#E6E4DD] bg-white p-3.5 shadow-soft">
              <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">{label}</p>
              <p className={`mt-1 font-display text-2xl font-extrabold ${cls}`}>{val}</p>
            </div>
          ))}
        </div>
      )}

      {/* Real Bus Data Freshness Monitor */}
      <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
        <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
          <Bus className="h-4 w-4 text-[#0F766E]" /> Public Bus Data Freshness &amp; Source Status
        </h2>
        <div className="mt-3 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {buses.map((b) => (
            <div key={b.id} className="flex items-center justify-between rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3.5 py-2.5 text-xs">
              <div>
                <p className="font-mono font-bold text-[#18181B]">{b.bus_number}</p>
                <p className="text-[11px] text-slate-500">
                  Route {b.route_number} • {b.data_source}
                </p>
              </div>
              <div className="text-right">
                <span
                  className={`rounded px-2 py-0.5 font-mono text-[10px] font-bold ${
                    b.is_stale ? 'bg-rose-100 text-rose-800' : 'bg-emerald-100 text-emerald-800'
                  }`}
                >
                  {b.is_stale ? 'STALE' : 'FRESH'}
                </span>
                <p className="mt-0.5 font-mono text-[10px] text-slate-500">
                  {b.staleness_seconds != null ? `${b.staleness_seconds}s ago` : 'No timestamp'}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Scikit-learn AI Demand Forecaster */}
      <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <Brain className="h-4 w-4 text-[#0F766E]" /> AI Demand Predictor (Scikit-learn RandomForestRegressor)
          </h2>
          {aiResult && (
            <span className="rounded-full bg-[#F1EFEA] px-3 py-0.5 font-mono text-[11px] font-bold text-[#18181B]">
              Test R² = {aiResult.evaluation_metrics.r2_score} • MAE = {aiResult.evaluation_metrics.mae}
            </span>
          )}
        </div>

        <div className="mt-3 grid gap-3 md:grid-cols-5">
          <select
            value={aiQuery.day_of_week}
            onChange={(e) => setAiQuery({ ...aiQuery, day_of_week: e.target.value })}
            className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs"
          >
            {['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'].map((d, i) => (
              <option key={d} value={i}>{d}</option>
            ))}
          </select>
          <input
            type="number"
            min={0}
            max={23}
            value={aiQuery.hour_of_day}
            onChange={(e) => setAiQuery({ ...aiQuery, hour_of_day: e.target.value })}
            className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs"
          />
          <label className="flex items-center gap-2 rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs">
            <input
              type="checkbox"
              checked={aiQuery.is_college_day}
              onChange={(e) => setAiQuery({ ...aiQuery, is_college_day: e.target.checked })}
            />
            College Day
          </label>
          <label className="flex items-center gap-2 rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs">
            <input
              type="checkbox"
              checked={aiQuery.bus_disruption_active}
              onChange={(e) => setAiQuery({ ...aiQuery, bus_disruption_active: e.target.checked })}
            />
            Disruption Active
          </label>
          <button
            type="button"
            onClick={() => runForecast(aiQuery)}
            className="rounded-xl bg-[#0F766E] px-4 py-2 text-xs font-bold text-white hover:bg-[#115E59]"
          >
            Run Forecast
          </button>
        </div>

        {aiResult && (
          <div className="mt-4 grid gap-4 rounded-xl bg-[#F8F7F4] p-4 sm:grid-cols-2">
            <div>
              <p className="text-[11px] font-semibold uppercase text-slate-500">Predicted Hourly Requests</p>
              <p className="font-display text-2xl font-extrabold text-[#0F766E]">
                {aiResult.predicted_ride_requests} req/hr{' '}
                <span className="text-xs font-bold uppercase text-slate-600">({aiResult.demand_level})</span>
              </p>
              <p className="mt-1 text-[11px] text-slate-500">{aiResult.evaluation_metrics.data_note}</p>
            </div>
            <div className="space-y-1.5 text-xs">
              {Object.entries(aiResult.feature_importance).map(([k, v]) => (
                <div key={k} className="flex items-center gap-2">
                  <span className="w-36 truncate text-slate-600">{k}</span>
                  <div className="h-1.5 flex-1 rounded-full bg-[#E6E4DD]">
                    <div className="h-full rounded-full bg-[#0F766E]" style={{ width: `${Math.round(v * 100)}%` }} />
                  </div>
                  <span className="w-10 text-right font-mono">{(v * 100).toFixed(0)}%</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Users & Activity Audit Logs */}
      <div className="grid gap-5 lg:grid-cols-2">
        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <Users className="h-4 w-4 text-[#0F766E]" /> Registered Users ({users.length})
          </h2>
          <div className="mt-3 max-h-72 space-y-2 overflow-y-auto pr-1 text-xs">
            {users.map((u) => (
              <div key={u.id} className="flex items-center justify-between rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2">
                <div>
                  <p className="font-bold text-[#18181B]">
                    {u.full_name} <span className="ml-1 rounded bg-white px-1.5 py-0.5 font-mono text-[10px] uppercase border border-[#E6E4DD]">{u.role}</span>
                  </p>
                  <p className="text-slate-500">{u.email}</p>
                </div>
                {u.role !== 'admin' && (
                  <button
                    type="button"
                    onClick={() => toggleSuspend(u)}
                    className={`rounded-lg px-2.5 py-1 text-[11px] font-bold ${
                      u.is_suspended ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-700'
                    }`}
                  >
                    {u.is_suspended ? 'Reinstate' : 'Suspend'}
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <Activity className="h-4 w-4 text-[#0F766E]" /> System Activity &amp; Rides
          </h2>
          <div className="mt-3 max-h-72 space-y-2 overflow-y-auto pr-1 text-xs">
            {rides.slice(0, 6).map((r) => (
              <div key={`r-${r.id}`} className="flex justify-between rounded-xl bg-[#F8F7F4] px-3 py-2">
                <span><b>Ride #{r.id}</b>: {r.student_name} ↔ {r.rider_name}</span>
                <span className="font-mono font-bold uppercase text-[#0F766E]">{r.status}</span>
              </div>
            ))}
            {logs.slice(0, 8).map((l) => (
              <div key={`l-${l.id}`} className="rounded-xl border border-[#E6E4DD] px-3 py-2 text-[11px] text-slate-600">
                <b className="font-mono text-[#18181B]">[{l.action}]</b> {l.target_entity} #{l.target_id}: {l.details}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
