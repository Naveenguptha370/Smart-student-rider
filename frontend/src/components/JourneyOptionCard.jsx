import React, { useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Bus,
  Car,
  ChevronDown,
  ChevronUp,
  Clock,
  Footprints,
  Repeat,
} from 'lucide-react';

export default function JourneyOptionCard({
  option,
  selected = false,
  onSelect,
  onBookCommunityRide,
  onInspectBusRoute,
}) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div
      onClick={() => onSelect && onSelect(option)}
      className={`animate-fade-up cursor-pointer rounded-2xl border bg-white p-4 transition duration-300 hover:-translate-y-0.5 ${
        selected
          ? 'border-[#0F766E] ring-2 ring-teal-500/20 shadow-panel'
          : 'border-[#E6E4DD] shadow-soft hover:border-[#0D9488]/60 hover:shadow-panel'
      }`}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-1.5">
            {(option.badges || []).map((badge) => (
              <span
                key={badge}
                className="rounded-md bg-[#0F766E] px-2 py-0.5 font-mono text-[10px] font-bold tracking-wide text-white"
              >
                {badge}
              </span>
            ))}
            {option.disruption_warning && (
              <span className="inline-flex items-center gap-1 rounded-md bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-900">
                <AlertTriangle className="h-3 w-3" /> DELAYED / DISRUPTED
              </span>
            )}
            {option.is_simulated && (
              <span className="rounded-md bg-[#F1EFEA] px-2 py-0.5 font-mono text-[10px] font-semibold text-slate-600">
                ESTIMATED / DEMO
              </span>
            )}
          </div>

          <h3 className="mt-2 font-display text-sm font-bold text-[#18181B] sm:text-base">
            {option.title}
          </h3>
          <p className="mt-0.5 text-xs text-slate-500">{option.subtitle}</p>
        </div>

        <div className="text-right">
          <div className="flex items-center justify-end gap-1 font-display text-lg font-extrabold text-[#18181B]">
            <Clock className="h-4 w-4 text-[#0D9488]" />
            {option.total_duration_minutes} min
          </div>
          <p className="text-xs font-semibold text-[#0F766E]">{option.fare_label}</p>
        </div>
      </div>

      {/* Segment Flow Pills */}
      <div className="mt-3 flex flex-wrap items-center gap-1.5">
        {option.segments.map((seg, i) => {
          const isWalk = seg.mode === 'walk';
          const isBus = seg.mode === 'public_bus';
          return (
            <React.Fragment key={i}>
              <span
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-semibold ${
                  isWalk
                    ? 'bg-[#F1EFEA] text-slate-600'
                    : isBus
                    ? 'bg-teal-50 text-[#0F766E] border border-teal-200'
                    : 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                }`}
              >
                {isWalk ? (
                  <Footprints className="h-3 w-3" />
                ) : isBus ? (
                  <Bus className="h-3 w-3" />
                ) : (
                  <Car className="h-3 w-3" />
                )}
                {seg.route_number ? `Bus ${seg.route_number}` : isWalk ? `Walk ${seg.duration_minutes}m` : seg.mode.replace('community_', '').toUpperCase()}
              </span>
              {i < option.segments.length - 1 && <ArrowRight className="h-3 w-3 text-slate-400" />}
            </React.Fragment>
          );
        })}
      </div>

      {/* Key Metrics Bar */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-[#F1EFEA] pt-3 text-xs text-slate-600">
        <div className="flex flex-wrap items-center gap-4">
          <span>
            Stops: <b className="text-[#18181B]">{option.stops_count}</b>
          </span>
          <span>
            Walk: <b className="text-[#18181B]">{option.walking_distance_km} km</b>
          </span>
          <span className="inline-flex items-center gap-1">
            <Repeat className="h-3 w-3 text-slate-400" />
            Transfers: <b className="text-[#18181B]">{option.transfers}</b>
          </span>
        </div>

        <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
          <button
            type="button"
            onClick={() => setExpanded(!expanded)}
            className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold text-slate-600 hover:bg-[#F1EFEA]"
          >
            Segments {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          </button>

          {option.route_id && onInspectBusRoute && (
            <button
              type="button"
              onClick={() => onInspectBusRoute(option.route_id)}
              className="rounded-lg bg-[#18181B] px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Inspect Route
            </button>
          )}
          {option.community_route_id && onBookCommunityRide && (
            <button
              type="button"
              onClick={() => onBookCommunityRide(option)}
              className="rounded-lg bg-[#0F766E] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#115E59]"
            >
              Request Ride
            </button>
          )}
        </div>
      </div>

      {/* Expandable Segment Breakdown */}
      {expanded && (
        <div className="mt-3 space-y-2 rounded-xl bg-[#F8F7F4] p-3 text-xs">
          {option.segments.map((seg, i) => (
            <div key={i} className="flex items-center justify-between gap-2 border-b border-[#E6E4DD] pb-2 last:border-0 last:pb-0">
              <div>
                <p className="font-semibold text-[#18181B]">{seg.label}</p>
                <p className="text-[11px] text-slate-500">
                  {seg.from_name} → {seg.to_name} • {seg.data_quality}
                </p>
              </div>
              <div className="shrink-0 text-right font-mono text-[11px] text-slate-700">
                <div>{seg.duration_minutes} min</div>
                <div className="text-slate-500">{seg.distance_km} km</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
