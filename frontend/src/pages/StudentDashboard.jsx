import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  Bookmark,
  Bus,
  Clock,
  Compass,
  KeyRound,
  ShieldAlert,
} from 'lucide-react';
import api from '../services/api';
import { LOCATION_PRESETS } from '../constants/locations';
import JourneySearch from '../components/JourneySearch';
import JourneyOptionCard from '../components/JourneyOptionCard';
import RouteMap from '../components/RouteMap';
import DisruptionNotice from '../components/DisruptionNotice';
import EditorialPageBanner from '../components/EditorialPageBanner';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

export default function StudentDashboard() {
  const locationState = useLocation().state;
  const navigate = useNavigate();

  const [originIdx, setOriginIdx] = useState(locationState?.originIdx ?? 1); // Benz Circle
  const [destIdx, setDestIdx] = useState(locationState?.destIdx ?? 4); // KL University
  const [travelDate, setTravelDate] = useState('2026-12-03');
  const [departureTime, setDepartureTime] = useState(locationState?.departureTime || '08:30');
  const [preferredMode, setPreferredMode] = useState(locationState?.preferredMode || 'any');

  const [plan, setPlan] = useState(null);
  const [selectedOption, setSelectedOption] = useState(null);
  const [buses, setBuses] = useState([]);
  const [rides, setRides] = useState([]);
  const [corridors, setCorridors] = useState([]);
  const [disruptions, setDisruptions] = useState([]);
  const [loadingPlan, setLoadingPlan] = useState(true);
  const [error, setError] = useState('');
  const [savingCorridor, setSavingCorridor] = useState(false);

  const origin = LOCATION_PRESETS[originIdx];
  const dest = LOCATION_PRESETS[destIdx];

  const runJourneyPlan = async (oIdx = originIdx, dIdx = destIdx, dep = departureTime, mode = preferredMode) => {
    const o = LOCATION_PRESETS[oIdx];
    const d = LOCATION_PRESETS[dIdx];
    setLoadingPlan(true);
    setError('');
    try {
      const res = await api.post('/api/journey/plan', {
        origin_name: o.name,
        origin_lat: o.lat,
        origin_lng: o.lng,
        dest_name: d.name,
        dest_lat: d.lat,
        dest_lng: d.lng,
        travel_date: travelDate,
        departure_time: dep,
        preferred_mode: mode,
      });
      setPlan(res.data);
      setSelectedOption(res.data.options?.[0] || null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to plan journey.');
    } finally {
      setLoadingPlan(false);
    }
  };

  useEffect(() => {
    runJourneyPlan();
    Promise.all([
      api.get('/api/rides/my'),
      api.get('/api/students/corridors'),
      api.get('/api/disruptions?active_only=true'),
      api.get('/api/buses/live?advance_demo=false'),
    ])
      .then(([rRes, cRes, dRes, bRes]) => {
        setRides(rRes.data);
        setCorridors(cRes.data);
        setDisruptions(dRes.data);
        setBuses(bRes.data.buses || []);
      })
      .catch(() => {});
  }, []);

  const handleSaveCurrentCorridor = async () => {
    setSavingCorridor(true);
    try {
      const res = await api.post('/api/students/corridors', {
        label: `${origin.name.split(',')[0]} → ${dest.name.split(',')[0]}`,
        origin_address: origin.name,
        origin_lat: origin.lat,
        origin_lng: origin.lng,
        destination_address: dest.name,
        destination_lat: dest.lat,
        destination_lng: dest.lng,
        preferred_mode: preferredMode,
        preferred_time: departureTime,
      });
      setCorridors((prev) => [res.data, ...prev]);
    } catch {} finally {
      setSavingCorridor(false);
    }
  };

  const handleApplySavedCorridor = (c) => {
    const oIdx = LOCATION_PRESETS.findIndex((p) => p.name === c.origin_address);
    const dIdx = LOCATION_PRESETS.findIndex((p) => p.name === c.destination_address);
    if (oIdx >= 0 && dIdx >= 0) {
      setOriginIdx(oIdx);
      setDestIdx(dIdx);
      setDepartureTime(c.preferred_time || '08:30');
      setPreferredMode(c.preferred_mode || 'any');
      runJourneyPlan(oIdx, dIdx, c.preferred_time || '08:30', c.preferred_mode || 'any');
    }
  };

  const handleRequestCommunityRide = async (option) => {
    if (!option.community_route_id) return;
    try {
      const res = await api.post('/api/rides/request', {
        community_route_id: option.community_route_id,
        pickup_address: origin.name,
        pickup_lat: origin.lat,
        pickup_lng: origin.lng,
        drop_address: dest.name,
        drop_lat: dest.lat,
        drop_lng: dest.lng,
        preferred_time: departureTime,
        vehicle_preference: preferredMode,
        is_disruption_mode: disruptions.length > 0,
      });
      navigate(`/rides/${res.data.id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not request ride.');
    }
  };

  const activeRide = rides.find((r) =>
    ['requested', 'accepted', 'otp_verified', 'in_progress'].includes(r.status)
  );
  const approachingBus = buses.find((b) => b.current_lat != null);

  const selectedSegments = selectedOption?.segments || [];
  const fitPoints =
    selectedSegments.flatMap((s) => s.geometry || []).length >= 2
      ? selectedSegments.flatMap((s) => s.geometry || [])
      : [
          [origin.lat, origin.lng],
          [dest.lat, dest.lng],
        ];

  return (
    <div className="space-y-5">
      <EditorialPageBanner
        eyebrow="STUDENT JOURNEY HUB"
        title="Where are you travelling today?"
        subtitle="Compare public bus corridors, multi-modal transfers, and verified community bike & car rides in one unified view."
        actions={
          <>
            <button
              type="button"
              onClick={handleSaveCurrentCorridor}
              disabled={savingCorridor}
              className="inline-flex items-center gap-1.5 border border-white/35 bg-white/10 px-4 py-2 text-xs font-semibold text-white backdrop-blur transition hover:bg-white hover:text-slate-950"
            >
              <Bookmark className="h-3.5 w-3.5" />
              {savingCorridor ? 'Saving...' : 'Save Corridor'}
            </button>
            <Link
              to="/sos"
              className="inline-flex items-center gap-1.5 border border-rose-400/50 bg-rose-500/25 px-4 py-2 text-xs font-bold text-rose-100 backdrop-blur transition hover:bg-rose-600 hover:text-white"
            >
              <ShieldAlert className="h-3.5 w-3.5" /> SOS
            </Link>
          </>
        }
      />

      <DisruptionNotice disruptions={disruptions} />

      {/* Active Ride Status Strip */}
      {activeRide && (
        <div className="flex flex-col justify-between gap-3 rounded-2xl border border-emerald-200 bg-emerald-50/70 p-4 sm:flex-row sm:items-center">
          <div className="flex flex-wrap items-center gap-3">
            <span className="rounded-lg bg-emerald-700 px-2.5 py-1 font-mono text-[10px] font-bold uppercase text-white">
              {activeRide.status.replace('_', ' ')}
            </span>
            <div className="text-xs">
              <p className="font-bold text-[#18181B]">
                {activeRide.pickup_address} → {activeRide.drop_address}
              </p>
              <p className="text-slate-600">
                Rider: <b>{activeRide.rider_name}</b> • {activeRide.vehicle_model}
              </p>
            </div>
            {activeRide.student_otp && (
              <span className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-300 bg-white px-3 py-1 text-xs">
                <KeyRound className="h-3.5 w-3.5 text-emerald-700" />
                OTP: <b className="font-mono text-sm tracking-widest text-emerald-800">{activeRide.student_otp}</b>
              </span>
            )}
          </div>
          <Link
            to={`/rides/${activeRide.id}`}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-[#18181B] px-4 py-2 text-xs font-bold text-white hover:bg-slate-800"
          >
            Track Live Ride <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      )}

      {/* Journey Search */}
      <JourneySearch
        originIdx={originIdx}
        destIdx={destIdx}
        onChangeOrigin={setOriginIdx}
        onChangeDest={setDestIdx}
        onSwap={() => {
          setOriginIdx(destIdx);
          setDestIdx(originIdx);
          runJourneyPlan(destIdx, originIdx);
        }}
        travelDate={travelDate}
        onChangeDate={setTravelDate}
        departureTime={departureTime}
        onChangeTime={setDepartureTime}
        preferredMode={preferredMode}
        onChangeMode={setPreferredMode}
        onSearch={() => runJourneyPlan()}
        loading={loadingPlan}
      />

      {/* Saved Corridors & Approaching Bus Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Saved Corridors:
          </span>
          {corridors.length === 0 ? (
            <span className="text-xs text-slate-500">Click "Save Corridor" to pin regular routes.</span>
          ) : (
            corridors.slice(0, 4).map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => handleApplySavedCorridor(c)}
                className="rounded-full border border-[#E6E4DD] bg-white px-3 py-1 text-xs font-semibold text-[#18181B] hover:border-[#0D9488] hover:text-[#0F766E]"
              >
                {c.label}
              </button>
            ))
          )}
        </div>

        {approachingBus && (
          <Link
            to="/buses"
            className="inline-flex items-center gap-2 rounded-full border border-[#E6E4DD] bg-white px-3.5 py-1 text-xs text-slate-700 hover:border-[#0D9488]"
          >
            <Bus className="h-3.5 w-3.5 text-[#0F766E]" />
            <span>
              <b>{approachingBus.route_number}</b> approaching{' '}
              <b>{approachingBus.next_stop_name || 'corridor stop'}</b> (~{approachingBus.eta_next_stop_minutes ?? '?'}m)
            </span>
            <span className="rounded bg-amber-100 px-1.5 py-0.5 font-mono text-[9px] font-bold text-amber-900">
              DEMO
            </span>
          </Link>
        )}
      </div>

      {error && <ErrorState message={error} onRetry={() => runJourneyPlan()} />}

      {/* Map-Centric Split View: Journey Alternatives + Interactive Map */}
      <div className="grid gap-5 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-6">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-1.5 font-display text-sm font-extrabold text-[#18181B]">
              <Compass className="h-4 w-4 text-[#0F766E]" />
              Recommended Journeys ({plan?.options_count || 0})
            </h2>
            {selectedOption && (
              <span className="text-[11px] font-medium text-slate-500">
                Fastest: <b className="text-[#18181B]">{plan?.options?.[0]?.total_duration_minutes} min</b>
              </span>
            )}
          </div>

          {loadingPlan ? (
            <LoadingState rows={3} />
          ) : !plan || plan.options.length === 0 ? (
            <EmptyState
              title="No direct routes matched"
              description="Try switching Preferred Mode to All Modes or expanding your search in Community Ride Discovery."
              action={
                <Link
                  to="/rides/search"
                  className="rounded-xl bg-[#0F766E] px-4 py-2 text-xs font-bold text-white"
                >
                  Open Community Ride Discovery
                </Link>
              }
            />
          ) : (
            <div className="space-y-3">
              {plan.options.map((opt) => (
                <JourneyOptionCard
                  key={opt.id}
                  option={opt}
                  selected={selectedOption?.id === opt.id}
                  onSelect={setSelectedOption}
                  onBookCommunityRide={handleRequestCommunityRide}
                  onInspectBusRoute={(rId) => navigate(`/buses/routes/${rId}`)}
                />
              ))}
              <p className="px-1 text-[11px] text-slate-500">{plan.dataset_note}</p>
            </div>
          )}
        </div>

        {/* Interactive Route Map */}
        <div className="lg:col-span-6">
          <div className="sticky top-20 space-y-3">
            {selectedOption && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-[#E6E4DD] bg-white px-4 py-3 text-xs shadow-soft">
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    Selected Journey Summary
                  </span>
                  <p className="font-bold text-[#18181B]">{selectedOption.title}</p>
                </div>
                <div className="flex items-center gap-4 font-mono text-xs">
                  <span className="inline-flex items-center gap-1 font-bold text-[#0F766E]">
                    <Clock className="h-3.5 w-3.5" /> {selectedOption.total_duration_minutes}m
                  </span>
                  <span>{selectedOption.stops_count} stops</span>
                  <span>{selectedOption.fare_label}</span>
                </div>
              </div>
            )}

            <RouteMap
              height="520px"
              pickupPoint={origin}
              dropPoint={dest}
              journeySegments={selectedSegments}
              buses={buses}
              fitBoundsPoints={fitPoints}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
