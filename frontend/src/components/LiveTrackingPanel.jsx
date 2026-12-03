import React from 'react';
import { Clock, Navigation, Radio } from 'lucide-react';

export default function LiveTrackingPanel({ ride, tracking }) {
  if (!ride) return null;

  return (
    <div className="rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft space-y-3">
      <div className="flex items-center justify-between">
        <span className="inline-flex items-center gap-1.5 text-xs font-bold text-[#18181B]">
          <Radio className={`h-3.5 w-3.5 ${tracking?.sharing_active ? 'text-emerald-600' : 'text-slate-400'}`} />
          Live GPS Telemetry
        </span>
        <span
          className={`rounded-md px-2 py-0.5 font-mono text-[10px] font-bold uppercase ${
            tracking?.sharing_active
              ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
              : 'bg-[#F1EFEA] text-slate-600'
          }`}
        >
          {tracking?.sharing_active ? 'SHARING ACTIVE' : 'STOPPED'}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2.5 rounded-xl bg-[#F8F7F4] p-3 text-xs">
        <div>
          <span className="text-[10px] font-semibold uppercase text-slate-400">Remaining</span>
          <p className="mt-0.5 flex items-center gap-1 font-mono font-bold text-[#18181B]">
            <Navigation className="h-3.5 w-3.5 text-[#0D9488]" />
            {tracking?.remaining_km ?? ride.estimated_distance_km} km
          </p>
        </div>
        <div>
          <span className="text-[10px] font-semibold uppercase text-slate-400">Estimated Arrival</span>
          <p className="mt-0.5 flex items-center gap-1 font-mono font-bold text-[#18181B]">
            <Clock className="h-3.5 w-3.5 text-[#0D9488]" />
            {tracking?.eta_minutes ?? ride.estimated_eta_minutes} min
          </p>
        </div>
      </div>

      <p className="font-mono text-[11px] text-slate-500">
        Last GPS Update:{' '}
        {tracking?.last_updated ? new Date(tracking.last_updated).toLocaleTimeString() : 'Awaiting rider signal'}
      </p>
    </div>
  );
}
