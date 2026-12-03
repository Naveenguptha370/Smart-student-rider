import React, { useEffect, useMemo, useState } from 'react';
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { AlertTriangle, ArrowUpDown, Car, Filter, Search, ShieldCheck } from 'lucide-react';
import api from '../services/api';
import { LOCATION_PRESETS } from '../constants/locations';
import RouteMap from '../components/RouteMap';
import RideMatchCard from '../components/RideMatchCard';
import EditorialPageBanner from '../components/EditorialPageBanner';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';
import { useAuth } from '../context/AuthContext';

export default function RideSearchAndMatchesPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const locationState = useLocation().state;

  const [pickupIdx, setPickupIdx] = useState(locationState?.originIdx ?? 1);
  const [dropIdx, setDropIdx] = useState(locationState?.destIdx ?? 4);
  const [pickupCustom, setPickupCustom] = useState(null);
  const [dropCustom, setDropCustom] = useState(null);
  const [mapPickMode, setMapPickMode] = useState('pickup');
  const [preferredTime, setPreferredTime] = useState(locationState?.departureTime || '08:30');
  const [vehiclePref, setVehiclePref] = useState('any');
  const [disruptionMode, setDisruptionMode] = useState(searchParams.get('disruption') === '1');

  // Discovery Filters (Section 7)
  const [minSeats, setMinSeats] = useState(1);
  const [maxDetourKm, setMaxDetourKm] = useState(6.0);
  const [fareFilter, setFareFilter] = useState('all'); // all | free | paid
  const [verifiedOnly, setVerifiedOnly] = useState(true);

  const [matches, setMatches] = useState([]);
  const [selectedMatch, setSelectedMatch] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [requestingId, setRequestingId] = useState(null);

  const pickup = pickupCustom || LOCATION_PRESETS[pickupIdx];
  const drop = dropCustom || LOCATION_PRESETS[dropIdx];

  const handleSearch = async (e, overridePickup = pickup, overrideDrop = drop) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const res = await api.get('/api/rides/matches', {
        params: {
          pickup_lat: overridePickup.lat,
          pickup_lng: overridePickup.lng,
          drop_lat: overrideDrop.lat,
          drop_lng: overrideDrop.lng,
          preferred_time: preferredTime,
          vehicle_preference: vehiclePref,
          disruption_mode: disruptionMode,
        },
      });
      setMatches(res.data);
      setSelectedMatch(res.data[0] || null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not fetch matching rides.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    handleSearch();
  }, []);

  const filteredMatches = useMemo(() => {
    return matches.filter((m) => {
      if (m.available_seats < Number(minSeats)) return false;
      const detour = m.detour_km ?? m.pickup_distance_km + m.drop_distance_km;
      if (detour > Number(maxDetourKm)) return false;
      if (fareFilter === 'free' && m.is_paid) return false;
      if (fareFilter === 'paid' && !m.is_paid) return false;
      if (verifiedOnly && !m.rider_verified) return false;
      return true;
    });
  }, [matches, minSeats, maxDetourKm, fareFilter, verifiedOnly]);

  const handleSwap = () => {
    const nextP = dropIdx;
    const nextD = pickupIdx;
    setPickupCustom(null);
    setDropCustom(null);
    setPickupIdx(nextP);
    setDropIdx(nextD);
    handleSearch(null, LOCATION_PRESETS[nextP], LOCATION_PRESETS[nextD]);
  };

  const handleMapClick = ([lat, lng]) => {
    if (mapPickMode === 'pickup') {
      setPickupCustom({ name: `Map Pin (${lat.toFixed(4)}, ${lng.toFixed(4)})`, lat, lng });
    } else {
      setDropCustom({ name: `Map Pin (${lat.toFixed(4)}, ${lng.toFixed(4)})`, lat, lng });
    }
  };

  const handleRequestRide = async (match) => {
    if (!user) {
      navigate('/login');
      return;
    }
    if (user.role !== 'student') {
      setError('Only student accounts can request community rides.');
      return;
    }
    setRequestingId(match.community_route_id);
    setError('');
    try {
      const res = await api.post('/api/rides/request', {
        community_route_id: match.community_route_id,
        pickup_address: pickup.name,
        pickup_lat: pickup.lat,
        pickup_lng: pickup.lng,
        drop_address: drop.name,
        drop_lat: drop.lat,
        drop_lng: drop.lng,
        preferred_time: preferredTime,
        vehicle_preference: vehiclePref,
        is_disruption_mode: disruptionMode,
      });
      navigate(`/rides/${res.data.id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to request ride.');
    } finally {
      setRequestingId(null);
    }
  };

  const fitPoints =
    selectedMatch?.route_geometry?.length >= 2
      ? selectedMatch.route_geometry
      : [
          [pickup.lat, pickup.lng],
          [drop.lat, drop.lng],
        ];

  return (
    <div className="space-y-5">
      <EditorialPageBanner
        eyebrow="CHECKPOINT OVERLAP ENGINE"
        title="Community Ride Discovery"
        subtitle="Discover verified bike & car commuters travelling in your direction and inspect checkpoint-by-checkpoint overlap."
      />

      {error && <ErrorState message={error} onRetry={() => handleSearch()} />}

      {/* Search & Filter Bar */}
      <form
        onSubmit={handleSearch}
        className="space-y-3 rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft"
      >
        <div className="grid gap-3 md:grid-cols-12 md:items-end">
          <div className="md:col-span-4">
            <label className="mb-1 block text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Pickup Location
            </label>
            <select
              value={pickupCustom ? 'custom' : pickupIdx}
              onChange={(e) => {
                setPickupCustom(null);
                setPickupIdx(Number(e.target.value));
              }}
              className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm font-medium focus:border-[#0D9488] focus:bg-white focus:outline-none"
            >
              {LOCATION_PRESETS.map((loc, idx) => (
                <option key={loc.name} value={idx}>
                  {loc.name}
                </option>
              ))}
              {pickupCustom && <option value="custom">{pickupCustom.name}</option>}
            </select>
          </div>

          <div className="flex justify-center md:col-span-1">
            <button
              type="button"
              onClick={handleSwap}
              title="Swap pickup and drop"
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] text-slate-600 hover:border-[#0D9488] hover:text-[#0F766E]"
            >
              <ArrowUpDown className="h-4 w-4" />
            </button>
          </div>

          <div className="md:col-span-4">
            <label className="mb-1 block text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Destination
            </label>
            <select
              value={dropCustom ? 'custom' : dropIdx}
              onChange={(e) => {
                setDropCustom(null);
                setDropIdx(Number(e.target.value));
              }}
              className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm font-medium focus:border-[#0D9488] focus:bg-white focus:outline-none"
            >
              {LOCATION_PRESETS.map((loc, idx) => (
                <option key={loc.name} value={idx}>
                  {loc.name}
                </option>
              ))}
              {dropCustom && <option value="custom">{dropCustom.name}</option>}
            </select>
          </div>

          <div className="md:col-span-3 flex gap-2">
            <div className="flex-1">
              <label className="mb-1 block text-[11px] font-bold uppercase tracking-wider text-slate-500">
                Time
              </label>
              <input
                type="time"
                value={preferredTime}
                onChange={(e) => setPreferredTime(e.target.value)}
                className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="mt-5 inline-flex items-center gap-1.5 rounded-xl bg-[#0F766E] px-4 py-2 text-sm font-bold text-white hover:bg-[#115E59] disabled:opacity-50"
            >
              <Search className="h-4 w-4" /> Match
            </button>
          </div>
        </div>

        {/* Discovery Filters Row */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#F1EFEA] pt-3 text-xs">
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="inline-flex items-center gap-1 font-bold uppercase tracking-wider text-slate-400">
              <Filter className="h-3.5 w-3.5" /> Filters:
            </span>
            <select
              value={vehiclePref}
              onChange={(e) => setVehiclePref(e.target.value)}
              className="rounded-lg border border-[#E6E4DD] bg-[#F8F7F4] px-2.5 py-1.5 font-medium"
            >
              <option value="any">All Vehicles</option>
              <option value="bike">Bike</option>
              <option value="car">Car</option>
              <option value="scooter">Scooter</option>
            </select>

            <select
              value={minSeats}
              onChange={(e) => setMinSeats(Number(e.target.value))}
              className="rounded-lg border border-[#E6E4DD] bg-[#F8F7F4] px-2.5 py-1.5 font-medium"
            >
              <option value={1}>1+ Seat</option>
              <option value={2}>2+ Seats</option>
              <option value={3}>3+ Seats</option>
            </select>

            <select
              value={maxDetourKm}
              onChange={(e) => setMaxDetourKm(Number(e.target.value))}
              className="rounded-lg border border-[#E6E4DD] bg-[#F8F7F4] px-2.5 py-1.5 font-medium"
            >
              <option value={2.0}>Detour ≤ 2 km</option>
              <option value={4.0}>Detour ≤ 4 km</option>
              <option value={6.0}>Detour ≤ 6 km</option>
              <option value={10.0}>Detour ≤ 10 km</option>
            </select>

            <select
              value={fareFilter}
              onChange={(e) => setFareFilter(e.target.value)}
              className="rounded-lg border border-[#E6E4DD] bg-[#F8F7F4] px-2.5 py-1.5 font-medium"
            >
              <option value="all">Free &amp; Demo Share</option>
              <option value="free">Free Rides Only</option>
              <option value="paid">Permitted Demo Share</option>
            </select>

            <label className="inline-flex items-center gap-1.5 rounded-lg border border-[#E6E4DD] bg-[#F8F7F4] px-2.5 py-1.5 font-medium">
              <input
                type="checkbox"
                checked={verifiedOnly}
                onChange={(e) => setVerifiedOnly(e.target.checked)}
                className="rounded text-[#0F766E]"
              />
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-700" /> Verified Only
            </label>

            <label className="inline-flex items-center gap-1.5 rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1.5 font-medium text-amber-900">
              <input
                type="checkbox"
                checked={disruptionMode}
                onChange={(e) => setDisruptionMode(e.target.checked)}
                className="rounded text-amber-700"
              />
              <AlertTriangle className="h-3.5 w-3.5" /> Disruption Radius
            </label>
          </div>

          <div className="flex items-center gap-1.5">
            <span className="text-[11px] text-slate-500">Click map to pin:</span>
            <button
              type="button"
              onClick={() => setMapPickMode('pickup')}
              className={`rounded-lg px-2.5 py-1 text-[11px] font-bold ${
                mapPickMode === 'pickup' ? 'bg-[#0D9488] text-white' : 'bg-[#F1EFEA] text-slate-700'
              }`}
            >
              Pickup
            </button>
            <button
              type="button"
              onClick={() => setMapPickMode('drop')}
              className={`rounded-lg px-2.5 py-1 text-[11px] font-bold ${
                mapPickMode === 'drop' ? 'bg-rose-700 text-white' : 'bg-[#F1EFEA] text-slate-700'
              }`}
            >
              Drop
            </button>
          </div>
        </div>
      </form>

      {/* Split Results + Interactive Map */}
      <div className="grid gap-5 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-sm font-extrabold text-[#18181B]">
              Direction-Matched Riders ({filteredMatches.length})
            </h2>
            <span className="text-[11px] text-slate-500">
              Ranked by route overlap, checkpoint proximity, timing &amp; rating
            </span>
          </div>

          {loading ? (
            <LoadingState rows={3} />
          ) : filteredMatches.length === 0 ? (
            <EmptyState
              icon={Car}
              title="No matching riders for these filters"
              description="Try relaxing the maximum detour distance, enabling Disruption Radius, or choosing another departure time."
            />
          ) : (
            <div className="space-y-3">
              {filteredMatches.map((m) => (
                <RideMatchCard
                  key={m.community_route_id}
                  match={m}
                  selected={selectedMatch?.community_route_id === m.community_route_id}
                  requesting={requestingId === m.community_route_id}
                  onSelect={setSelectedMatch}
                  onRequest={handleRequestRide}
                />
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-5">
          <div className="sticky top-20">
            <RouteMap
              height="480px"
              pickupPoint={pickup}
              dropPoint={drop}
              communityRoutes={selectedMatch ? [selectedMatch] : filteredMatches}
              fitBoundsPoints={fitPoints}
              onMapClick={handleMapClick}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
