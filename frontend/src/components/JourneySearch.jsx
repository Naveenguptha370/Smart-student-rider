import React, { useState } from 'react';
import { ArrowUpDown, Calendar, Clock, MapPin, Search } from 'lucide-react';
import { LOCATION_PRESETS } from '../constants/locations';

export default function JourneySearch({
  originIdx,
  destIdx,
  onChangeOrigin,
  onChangeDest,
  onSwap,
  travelDate,
  onChangeDate,
  departureTime,
  onChangeTime,
  preferredMode,
  onChangeMode,
  onSearch,
  loading = false,
  compact = false,
}) {
  const [queryFilter, setQueryFilter] = useState('');

  const filteredPresets = queryFilter.trim()
    ? LOCATION_PRESETS.filter((p) => p.name.toLowerCase().includes(queryFilter.trim().toLowerCase()))
    : LOCATION_PRESETS;

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onSearch();
      }}
      className="rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft sm:p-5"
    >
      {!compact && (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
            Smart Journey Planner
          </span>
          <input
            type="text"
            value={queryFilter}
            onChange={(e) => setQueryFilter(e.target.value)}
            placeholder="Filter stops & colleges..."
            className="w-48 rounded-lg border border-[#E6E4DD] bg-[#F8F7F4] px-2.5 py-1 text-xs text-[#18181B] placeholder:text-slate-400 focus:border-[#0D9488] focus:outline-none"
          />
        </div>
      )}

      <div className="grid gap-3 md:grid-cols-12 md:items-end">
        {/* Origin */}
        <div className="md:col-span-4">
          <label className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            <span className="h-2 w-2 rounded-full bg-[#0D9488]" /> Starting Location
          </label>
          <div className="relative">
            <MapPin className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#0D9488]" />
            <select
              value={originIdx}
              onChange={(e) => onChangeOrigin(Number(e.target.value))}
              className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] py-2 pl-9 pr-3 text-sm font-medium text-[#18181B] focus:border-[#0D9488] focus:bg-white focus:outline-none"
            >
              {LOCATION_PRESETS.map((loc, idx) => {
                if (
                  queryFilter.trim() &&
                  idx !== originIdx &&
                  !filteredPresets.some((f) => f.name === loc.name)
                ) {
                  return null;
                }
                return (
                  <option key={loc.name} value={idx}>
                    {loc.name}
                  </option>
                );
              })}
            </select>
          </div>
        </div>

        {/* Swap Button */}
        <div className="flex justify-center md:col-span-1">
          <button
            type="button"
            onClick={onSwap}
            title="Swap origin and destination"
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] text-slate-600 transition hover:border-[#0D9488] hover:bg-teal-50 hover:text-[#0F766E]"
          >
            <ArrowUpDown className="h-4 w-4" />
          </button>
        </div>

        {/* Destination */}
        <div className="md:col-span-4">
          <label className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            <span className="h-2 w-2 rounded-full bg-rose-600" /> Destination
          </label>
          <div className="relative">
            <MapPin className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-rose-600" />
            <select
              value={destIdx}
              onChange={(e) => onChangeDest(Number(e.target.value))}
              className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] py-2 pl-9 pr-3 text-sm font-medium text-[#18181B] focus:border-[#0D9488] focus:bg-white focus:outline-none"
            >
              {LOCATION_PRESETS.map((loc, idx) => {
                if (
                  queryFilter.trim() &&
                  idx !== destIdx &&
                  !filteredPresets.some((f) => f.name === loc.name)
                ) {
                  return null;
                }
                return (
                  <option key={loc.name} value={idx}>
                    {loc.name}
                  </option>
                );
              })}
            </select>
          </div>
        </div>

        {/* Mode */}
        <div className="md:col-span-3">
          <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Preferred Mode
          </label>
          <select
            value={preferredMode}
            onChange={(e) => onChangeMode(e.target.value)}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm font-medium text-[#18181B] focus:border-[#0D9488] focus:bg-white focus:outline-none"
          >
            <option value="any">All Modes (Bus + Rides)</option>
            <option value="bus">Public Buses Only</option>
            <option value="community">Community Rides (Bike/Car)</option>
            <option value="bike">Bike / Scooter Only</option>
            <option value="car">Car Only</option>
          </select>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-[#F1EFEA] pt-3">
        <div className="flex flex-wrap items-center gap-3">
          <label className="inline-flex items-center gap-1.5 rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-1.5 text-xs font-medium text-slate-700">
            <Calendar className="h-3.5 w-3.5 text-slate-500" />
            <input
              type="date"
              value={travelDate}
              onChange={(e) => onChangeDate(e.target.value)}
              className="bg-transparent focus:outline-none"
            />
          </label>
          <label className="inline-flex items-center gap-1.5 rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-1.5 text-xs font-medium text-slate-700">
            <Clock className="h-3.5 w-3.5 text-slate-500" />
            <input
              type="time"
              value={departureTime}
              onChange={(e) => onChangeTime(e.target.value)}
              className="bg-transparent focus:outline-none"
            />
          </label>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl bg-[#0F766E] px-5 py-2.5 text-sm font-semibold text-white shadow-soft transition hover:bg-[#115E59] disabled:opacity-60"
        >
          <Search className="h-4 w-4" />
          {loading ? 'Planning Journey...' : 'Find Best Journeys'}
        </button>
      </div>
    </form>
  );
}
