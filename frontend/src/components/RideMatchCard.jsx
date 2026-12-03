import React from 'react';
import { ArrowRight, Clock, MapPin } from 'lucide-react';
import RiderProfileCard from './RiderProfileCard';

export default function RideMatchCard({
  match,
  selected = false,
  requesting = false,
  onSelect,
  onRequest,
}) {
  const overlapPct = match.route_overlap_pct ?? match.breakdown?.route_similarity ?? 0;
  const detourKm = match.detour_km ?? Number((match.pickup_distance_km + match.drop_distance_km).toFixed(2));

  return (
    <div
      onClick={() => onSelect && onSelect(match)}
      className={`animate-fade-up cursor-pointer rounded-2xl border bg-white p-4 transition duration-300 hover:-translate-y-0.5 sm:p-5 ${
        selected
          ? 'border-[#0F766E] ring-2 ring-teal-500/20 shadow-panel'
          : 'border-[#E6E4DD] shadow-soft hover:border-[#0D9488]/60 hover:shadow-panel'
      }`}
    >
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div className="flex-1 space-y-2.5">
          <RiderProfileCard
            riderName={match.rider_name}
            verified={match.rider_verified}
            rating={match.rider_rating}
            vehicleType={match.vehicle_type}
            vehicleModel={match.vehicle_model}
            registrationNumber={match.registration_number}
            availableSeats={match.available_seats}
          />

          {/* Checkpoint Route Comparison */}
          <div className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] p-3 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-slate-500">Checkpoint Overlap Comparison</span>
              <span className="font-mono text-[11px] font-bold text-[#0F766E]">
                {overlapPct}% route overlap • {detourKm} km detour
              </span>
            </div>

            {match.checkpoints_list?.length > 0 && (
              <div className="mt-2 flex flex-wrap items-center gap-1 text-[11px] text-slate-600">
                {match.checkpoints_list.map((cp, idx) => {
                  const isPickup = cp === match.matched_checkpoint_name;
                  const isDrop = cp === match.drop_checkpoint_name;
                  return (
                    <React.Fragment key={idx}>
                      <span
                        className={`rounded-md px-1.5 py-0.5 ${
                          isPickup
                            ? 'bg-teal-600 font-bold text-white'
                            : isDrop
                            ? 'bg-[#18181B] font-bold text-white'
                            : 'bg-white text-slate-600 border border-[#E6E4DD]'
                        }`}
                      >
                        {cp.split(',')[0]}
                      </span>
                      {idx < match.checkpoints_list.length - 1 && (
                        <ArrowRight className="h-3 w-3 shrink-0 text-slate-400" />
                      )}
                    </React.Fragment>
                  );
                })}
              </div>
            )}

            <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-600">
              <span>
                <MapPin className="mr-0.5 inline h-3 w-3 text-[#0D9488]" />
                Pickup: <b className="text-[#18181B]">{match.matched_checkpoint_name}</b> ({match.pickup_distance_km} km)
              </span>
              {match.drop_checkpoint_name && (
                <span>
                  Drop: <b className="text-[#18181B]">{match.drop_checkpoint_name}</b> ({match.drop_distance_km} km)
                </span>
              )}
            </div>
          </div>
        </div>

        <div
          className="flex shrink-0 flex-row items-center justify-between gap-3 sm:flex-col sm:items-end"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="text-left sm:text-right">
            <span className="inline-block rounded-lg bg-[#0F766E] px-2.5 py-1 font-mono text-xs font-bold text-white">
              Score {match.matching_score}/100
            </span>
            <p className="mt-1.5 flex items-center gap-1 text-xs font-semibold text-[#18181B] sm:justify-end">
              <Clock className="h-3.5 w-3.5 text-[#0D9488]" /> Departs {match.departure_time} • ~{match.estimated_eta_minutes}m
            </p>
            <p className="text-[11px] font-semibold text-emerald-700">
              {match.is_paid ? `₹${match.estimated_cost} (Demo Share)` : 'FREE Community Ride'}
            </p>
          </div>

          <button
            type="button"
            onClick={() => onRequest && onRequest(match)}
            disabled={requesting}
            className="rounded-xl bg-[#18181B] px-4 py-2 text-xs font-bold text-white transition hover:bg-slate-800 disabled:opacity-50"
          >
            {requesting ? 'Requesting...' : 'Request Ride'}
          </button>
        </div>
      </div>

      {/* Factor Breakdown Bars */}
      <div className="mt-3 grid grid-cols-2 gap-2 border-t border-[#F1EFEA] pt-3 text-[11px] sm:grid-cols-5">
        {[
          ['Route Overlap', match.breakdown.route_similarity],
          ['Pickup Prox.', match.breakdown.pickup_proximity],
          ['Time Fit', match.breakdown.time_compatibility],
          ['Drop Prox.', match.breakdown.destination_proximity],
          ['Rider Rating', match.breakdown.rider_rating_score],
        ].map(([label, val]) => (
          <div key={label}>
            <div className="flex justify-between text-slate-500">
              <span>{label}</span>
              <b className="text-[#18181B]">{val}%</b>
            </div>
            <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-[#F1EFEA]">
              <div className="h-full rounded-full bg-[#0D9488]" style={{ width: `${val}%` }} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
