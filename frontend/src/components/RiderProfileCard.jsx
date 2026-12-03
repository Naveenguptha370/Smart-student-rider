import React from 'react';
import { Car, CheckCircle2, Star } from 'lucide-react';

export default function RiderProfileCard({
  riderName,
  verified,
  rating,
  vehicleType,
  vehicleModel,
  registrationNumber,
  availableSeats,
}) {
  return (
    <div className="flex items-start justify-between gap-3">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-display text-sm font-extrabold text-[#18181B] sm:text-base">
            {riderName}
          </span>
          {verified && (
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
              <CheckCircle2 className="h-3 w-3" /> Verified Rider
            </span>
          )}
          <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 border border-amber-200 px-2 py-0.5 text-[10px] font-bold text-amber-800">
            <Star className="h-3 w-3 fill-amber-500 text-amber-500" /> {rating ?? '5.0'}
          </span>
        </div>
        <p className="mt-1 text-xs font-medium text-slate-600">
          <Car className="mr-1 inline h-3.5 w-3.5 text-[#0F766E]" />
          <span className="uppercase font-semibold">{vehicleType}</span> • {vehicleModel}{' '}
          <span className="font-mono text-[11px] text-slate-500">({registrationNumber})</span>
          {availableSeats != null && (
            <span className="ml-1.5 font-semibold text-[#18181B]">
              • {availableSeats} seat{availableSeats > 1 ? 's' : ''} left
            </span>
          )}
        </p>
      </div>
    </div>
  );
}
