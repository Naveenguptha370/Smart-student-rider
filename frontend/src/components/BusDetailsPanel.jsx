import React from 'react';
import { Bus, Clock, Gauge, Radio, Users } from 'lucide-react';
import RouteTimeline from './RouteTimeline';

export default function BusDetailsPanel({
  route,
  bus,
  onSelectStop,
}) {
  if (!route) {
    return (
      <div className="rounded-2xl border border-[#E6E4DD] bg-white p-6 text-center text-xs text-slate-500">
        Select a bus route or bus marker on the map to view its complete stop-by-stop timeline.
      </div>
    );
  }

  return (
    <div className="space-y-4 rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[#F1EFEA] pb-3.5">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-lg bg-[#0F766E] px-2.5 py-0.5 font-mono text-xs font-bold text-white">
              <Bus className="h-3.5 w-3.5" /> {route.route_number}
            </span>
            <span className="inline-flex items-center gap-1 rounded-md bg-amber-100 px-2 py-0.5 font-mono text-[10px] font-bold text-amber-900">
              <Radio className="h-3 w-3" />
              {bus?.is_simulated === false ? `LIVE: ${bus.data_source}` : 'SIMULATED GPS — DEMO DATA'}
            </span>
          </div>
          <h2 className="mt-2 font-display text-base font-extrabold text-[#18181B]">
            {route.route_name}
          </h2>
          <p className="mt-0.5 text-xs text-slate-500">
            {route.origin_name} → {route.destination_name} • {route.schedule_summary}
          </p>
        </div>
      </div>

      {/* Live Telemetry Strip */}
      {bus && (
        <div className="grid grid-cols-2 gap-2.5 rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] p-3 text-xs sm:grid-cols-4">
          <div>
            <span className="text-[10px] font-semibold uppercase text-slate-400">Bus Unit</span>
            <p className="font-mono font-bold text-[#18181B]">{bus.bus_number}</p>
          </div>
          <div>
            <span className="flex items-center gap-1 text-[10px] font-semibold uppercase text-slate-400">
              <Gauge className="h-3 w-3" /> Speed
            </span>
            <p className="font-mono font-bold text-[#18181B]">
              {bus.speed_kmh ? `${bus.speed_kmh} km/h` : 'N/A'}
            </p>
          </div>
          <div>
            <span className="flex items-center gap-1 text-[10px] font-semibold uppercase text-slate-400">
              <Users className="h-3 w-3" /> Occupancy
            </span>
            <p className="font-semibold capitalize text-[#18181B]">{bus.occupancy_level}</p>
          </div>
          <div>
            <span className="flex items-center gap-1 text-[10px] font-semibold uppercase text-slate-400">
              <Clock className="h-3 w-3" /> Status
            </span>
            <p
              className={`font-bold ${
                bus.status === 'delayed' ? 'text-rose-700' : 'text-emerald-700'
              }`}
            >
              {bus.status.toUpperCase()} {bus.delay_minutes > 0 ? `(+${bus.delay_minutes}m)` : ''}
            </p>
          </div>
          <div className="col-span-2 sm:col-span-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#E6E4DD] pt-2 text-[11px] text-slate-600">
            <span>
              Next Stop: <b className="text-[#0F766E]">{bus.next_stop_name || 'N/A'}</b>{' '}
              {bus.eta_next_stop_minutes != null ? `(Est. ${bus.eta_next_stop_minutes} min)` : ''}
            </span>
            <span className="font-mono text-[10px] text-slate-500">
              Updated: {bus.last_updated ? new Date(bus.last_updated).toLocaleTimeString() : 'Unknown'}
              {bus.is_stale ? ' • STALE' : ''}
            </span>
          </div>
        </div>
      )}

      {/* Complete Vertical Timeline */}
      <RouteTimeline
        stops={route.stops || []}
        currentStopOrder={bus?.current_stop_order ?? null}
        busStatus={bus?.status || 'on_time'}
        delayMinutes={bus?.delay_minutes || 0}
        onSelectStop={onSelectStop}
        datasetNote={
          (route.stops || []).length >= 7
            ? 'Verified Demo Corridor Stops'
            : 'Partial / Demo Stop List'
        }
      />
    </div>
  );
}
