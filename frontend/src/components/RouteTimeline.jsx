import React from 'react';
import { Bus, Check, Flag, MapPin, Navigation } from 'lucide-react';
import { haversineKm } from '../utils/geo';

export default function RouteTimeline({
  stops = [],
  currentStopOrder = null,
  busStatus = 'on_time',
  delayMinutes = 0,
  boardStopOrder = null,
  alightStopOrder = null,
  onSelectStop = null,
  datasetNote = 'Corridor demo stop sequence',
}) {
  if (!stops || stops.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-[#D6D3C9] bg-[#F8F7F4] p-4 text-xs text-slate-500">
        Stop list unavailable or incomplete for this route.
      </div>
    );
  }

  const ordered = [...stops].sort((a, b) => a.stop_order - b.stop_order);

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between text-[11px] text-slate-500">
        <span className="font-semibold uppercase tracking-wider text-slate-400">
          Stop-by-Stop Journey ({ordered.length} stops)
        </span>
        <span className="rounded-md bg-[#F1EFEA] px-2 py-0.5 font-medium text-slate-600">
          {datasetNote}
        </span>
      </div>

      <ol className="relative space-y-0.5 pl-2">
        {ordered.map((stop, idx) => {
          const prev = idx > 0 ? ordered[idx - 1] : null;
          const distFromPrev = prev
            ? haversineKm(prev.latitude, prev.longitude, stop.latitude, stop.longitude).toFixed(1)
            : null;

          const isPassed = currentStopOrder != null && stop.stop_order < currentStopOrder;
          const isCurrent = currentStopOrder != null && stop.stop_order === currentStopOrder;
          const isDestination = idx === ordered.length - 1;
          const isBoarding = boardStopOrder != null && stop.stop_order === boardStopOrder;
          const isAlighting = alightStopOrder != null && stop.stop_order === alightStopOrder;

          return (
            <li
              key={stop.id || stop.stop_order}
              onClick={() => onSelectStop && onSelectStop(stop)}
              className={`group relative flex gap-3 rounded-xl px-2.5 py-2.5 transition ${
                onSelectStop ? 'cursor-pointer hover:bg-[#F8F7F4]' : ''
              } ${isCurrent ? 'bg-teal-50/80 ring-1 ring-teal-200' : ''}`}
            >
              {/* Timeline Rail */}
              <div className="relative flex flex-col items-center">
                <div
                  className={`z-10 flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[10px] font-bold transition ${
                    isCurrent
                      ? 'bg-[#0F766E] text-white shadow-sm ring-4 ring-teal-100'
                      : isDestination
                      ? 'bg-[#18181B] text-white'
                      : isPassed
                      ? 'bg-emerald-100 text-emerald-800'
                      : 'border-2 border-[#CBD5E1] bg-white text-slate-600'
                  }`}
                >
                  {isCurrent ? (
                    <Bus className="h-3.5 w-3.5" />
                  ) : isDestination ? (
                    <Flag className="h-3 w-3" />
                  ) : isPassed ? (
                    <Check className="h-3 w-3" />
                  ) : (
                    stop.stop_order
                  )}
                </div>
                {idx < ordered.length - 1 && (
                  <div
                    className={`my-0.5 w-0.5 flex-1 ${
                      isPassed ? 'bg-emerald-300' : 'bg-[#E6E4DD]'
                    }`}
                  />
                )}
              </div>

              {/* Stop Content */}
              <div className="min-w-0 flex-1 pb-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p
                    className={`truncate text-xs font-semibold ${
                      isPassed ? 'text-slate-400' : isCurrent ? 'text-[#0F766E] font-bold' : 'text-[#18181B]'
                    }`}
                  >
                    {stop.stop_name}
                  </p>
                  <span className="font-mono text-[11px] font-medium text-slate-500">
                    +{stop.scheduled_offset_minutes + (isPassed ? 0 : delayMinutes)}m
                  </span>
                </div>

                <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500">
                  <span className="font-mono text-[10px] text-slate-400">{stop.stop_code}</span>
                  {distFromPrev && <span>• {distFromPrev} km from prev</span>}
                  {isCurrent && (
                    <span className="inline-flex items-center gap-1 rounded bg-teal-600 px-1.5 py-0.5 text-[10px] font-bold text-white">
                      <Navigation className="h-2.5 w-2.5" /> Bus near here ({busStatus})
                    </span>
                  )}
                  {isBoarding && (
                    <span className="inline-flex items-center gap-0.5 rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-bold text-emerald-800">
                      <MapPin className="h-2.5 w-2.5" /> Board
                    </span>
                  )}
                  {isAlighting && (
                    <span className="inline-flex items-center gap-0.5 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
                      Drop-off
                    </span>
                  )}
                </div>
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
