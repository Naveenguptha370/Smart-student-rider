import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, Bus, MapPin, Radio, RefreshCw, Search } from 'lucide-react';
import api from '../services/api';
import RouteMap from '../components/RouteMap';
import BusDetailsPanel from '../components/BusDetailsPanel';
import EditorialPageBanner from '../components/EditorialPageBanner';
import { ErrorState, LoadingState } from '../components/StateViews';
import { useAuth } from '../context/AuthContext';

export default function PublicBusMapPage() {
  const { user } = useAuth();
  const [routes, setRoutes] = useState([]);
  const [buses, setBuses] = useState([]);
  const [feedStatus, setFeedStatus] = useState(null);
  const [search, setSearch] = useState('');
  const [selectedRouteId, setSelectedRouteId] = useState(null);
  const [selectedBusId, setSelectedBusId] = useState(null);
  const [focusTarget, setFocusTarget] = useState(null);
  const [fitBoundsPoints, setFitBoundsPoints] = useState(null);
  const [userLocation, setUserLocation] = useState(null);
  const [nearbyStops, setNearbyStops] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [reportModal, setReportModal] = useState(false);
  const [notice, setNotice] = useState('');
  const [reportForm, setReportForm] = useState({
    title: '',
    affected_area: 'Benz Circle - Tadepalli',
    disruption_type: 'bus_delay',
    severity: 'moderate',
    description: '',
  });

  const loadRoutes = async (q = '') => {
    try {
      const res = await api.get('/api/buses/routes', { params: q ? { search: q } : {} });
      setRoutes(res.data);
      if (!selectedRouteId && res.data.length > 0) {
        setSelectedRouteId(res.data[0].id);
      }
    } catch {
      setError('Could not load public bus routes.');
    } finally {
      setLoading(false);
    }
  };

  const refreshLiveBuses = () => {
    api
      .get('/api/buses/live?advance_demo=true')
      .then((res) => {
        setBuses(res.data.buses || []);
        setFeedStatus(res.data.feed_status);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadRoutes();
    refreshLiveBuses();
    const timer = setInterval(refreshLiveBuses, 5000);
    return () => clearInterval(timer);
  }, []);

  const selectedRoute = routes.find((r) => r.id === selectedRouteId) || routes[0] || null;
  const activeBus =
    buses.find((b) => b.id === selectedBusId) ||
    buses.find((b) => selectedRoute && b.route_id === selectedRoute.id) ||
    null;

  const handleSelectRoute = (route) => {
    setSelectedRouteId(route.id);
    const matchingBus = buses.find((b) => b.route_id === route.id);
    setSelectedBusId(matchingBus ? matchingBus.id : null);
    if (route.stops?.length >= 2) {
      setFitBoundsPoints(route.stops.map((s) => [s.latitude, s.longitude]));
    }
  };

  const handleSelectBus = (bus) => {
    setSelectedBusId(bus.id);
    setSelectedRouteId(bus.route_id);
    if (bus.current_lat != null && bus.current_lng != null) {
      setFocusTarget({ lat: bus.current_lat, lng: bus.current_lng, zoom: 14 });
    }
  };

  const handleSelectStop = (stop) => {
    setFocusTarget({ lat: stop.latitude, lng: stop.longitude, zoom: 15 });
  };

  const handleFindNearbyStops = () => {
    const fallback = { lat: 16.5008, lng: 80.6540 };
    const fetchStops = (lat, lng) => {
      setUserLocation({ lat, lng });
      setFocusTarget({ lat, lng, zoom: 14 });
      api
        .get('/api/buses/stops', { params: { lat, lng, radius_km: 6 } })
        .then((res) => setNearbyStops(res.data))
        .catch(() => {});
    };

    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => fetchStops(pos.coords.latitude, pos.coords.longitude),
        () => fetchStops(fallback.lat, fallback.lng),
        { timeout: 3000 }
      );
    } else {
      fetchStops(fallback.lat, fallback.lng);
    }
  };

  const handleSubmitDisruption = async (e) => {
    e.preventDefault();
    try {
      await api.post('/api/disruptions/report', reportForm);
      setReportModal(false);
      setReportForm({
        title: '',
        affected_area: 'Benz Circle - Tadepalli',
        disruption_type: 'bus_delay',
        severity: 'moderate',
        description: '',
      });
      setNotice('Report queued for administrator verification. Unverified reports do not trigger disruptions automatically.');
    } catch (err) {
      setNotice(err.response?.data?.detail || 'Please sign in to submit a disruption report.');
    }
  };

  const displayedStops = selectedRoute?.stops || [];
  const displayedBuses = selectedRoute
    ? buses.filter((b) => b.route_id === selectedRoute.id)
    : buses;

  return (
    <div className="space-y-5">
      <EditorialPageBanner
        eyebrow="LIVE CORRIDOR TELEMETRY"
        title="Public Bus Explorer & Live Tracking"
        subtitle="Select any bus route or moving marker to inspect road-snapped OpenStreetMap geometry and every stop along the corridor."
        badge={
          <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-300/40 bg-amber-400/20 px-3 py-0.5 font-mono text-[10px] font-bold text-amber-200 backdrop-blur">
            <Radio className="h-3 w-3 animate-pulse" />
            {feedStatus?.is_simulated === false
              ? `LIVE FEED: ${feedStatus.data_source}`
              : 'SIMULATED GPS — DEMO DATA'}
          </span>
        }
        actions={
          <>
            <button
              type="button"
              onClick={handleFindNearbyStops}
              className="inline-flex items-center gap-1.5 border border-white/35 bg-white/10 px-3.5 py-2 text-xs font-semibold text-white backdrop-blur transition hover:bg-white hover:text-slate-950"
            >
              <MapPin className="h-3.5 w-3.5" /> Nearby Stops
            </button>
            <button
              type="button"
              onClick={refreshLiveBuses}
              className="inline-flex items-center gap-1.5 border border-white/35 bg-white/10 px-3.5 py-2 text-xs font-semibold text-white backdrop-blur transition hover:bg-white hover:text-slate-950"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Step GPS
            </button>
            {user && (
              <button
                type="button"
                onClick={() => setReportModal(!reportModal)}
                className="inline-flex items-center gap-1.5 border border-amber-400/50 bg-amber-500/25 px-3.5 py-2 text-xs font-semibold text-amber-100 backdrop-blur transition hover:bg-amber-500 hover:text-slate-950"
              >
                <AlertTriangle className="h-3.5 w-3.5" /> Report Delay
              </button>
            )}
          </>
        }
      />

      {notice && (
        <div className="rounded-2xl border border-teal-200 bg-teal-50 px-4 py-3 text-xs font-medium text-teal-900">
          {notice}
        </div>
      )}
      {error && <ErrorState message={error} onRetry={() => loadRoutes(search)} />}

      {reportModal && (
        <form onSubmit={handleSubmitDisruption} className="space-y-3 rounded-2xl border border-amber-200 bg-amber-50/70 p-4">
          <h3 className="text-xs font-bold uppercase tracking-wider text-amber-950">
            Submit Bus Delay / Overcrowding Observation
          </h3>
          <div className="grid gap-3 sm:grid-cols-3">
            <input
              type="text"
              required
              placeholder="Title (e.g. Route 222 delayed at Benz Circle)"
              value={reportForm.title}
              onChange={(e) => setReportForm({ ...reportForm, title: e.target.value })}
              className="rounded-xl border border-amber-300 bg-white px-3 py-2 text-xs"
            />
            <input
              type="text"
              required
              placeholder="Affected Corridor"
              value={reportForm.affected_area}
              onChange={(e) => setReportForm({ ...reportForm, affected_area: e.target.value })}
              className="rounded-xl border border-amber-300 bg-white px-3 py-2 text-xs"
            />
            <select
              value={reportForm.disruption_type}
              onChange={(e) => setReportForm({ ...reportForm, disruption_type: e.target.value })}
              className="rounded-xl border border-amber-300 bg-white px-3 py-2 text-xs"
            >
              <option value="bus_delay">Bus Delay</option>
              <option value="overcrowding">Overcrowding</option>
              <option value="shortage">Insufficient Buses</option>
              <option value="route_diversion">Route Diversion</option>
            </select>
          </div>
          <textarea
            required
            rows={2}
            placeholder="Observed details..."
            value={reportForm.description}
            onChange={(e) => setReportForm({ ...reportForm, description: e.target.value })}
            className="w-full rounded-xl border border-amber-300 bg-white px-3 py-2 text-xs"
          />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setReportModal(false)} className="px-3 py-1.5 text-xs font-semibold text-slate-600">
              Cancel
            </button>
            <button type="submit" className="rounded-xl bg-amber-800 px-4 py-1.5 text-xs font-bold text-white">
              Submit for Verification
            </button>
          </div>
        </form>
      )}

      {/* Map-Centric Split Screen: Map First on Mobile, Left Panel + Large Map on Desktop */}
      <div className="grid gap-5 lg:grid-cols-12">
        {/* Map Column (shows first on mobile, right 7 cols on desktop) */}
        <div className="order-1 space-y-4 lg:order-2 lg:col-span-7 xl:col-span-8">
          <div className="lg:sticky lg:top-20 space-y-4">
            <RouteMap
              height="520px"
              busRoutes={routes}
              selectedRouteId={selectedRoute?.id}
              buses={buses}
              selectedBusId={activeBus?.id}
              stops={displayedStops}
              activeStopOrder={activeBus?.current_stop_order}
              userLocation={userLocation}
              focusTarget={focusTarget}
              fitBoundsPoints={fitBoundsPoints}
              onSelectBus={handleSelectBus}
              onSelectStop={handleSelectStop}
            />

            {/* Live Bus Units Strip */}
            <div className="grid gap-2.5 sm:grid-cols-2">
              {displayedBuses.map((bus) => (
                <button
                  key={bus.id}
                  type="button"
                  onClick={() => handleSelectBus(bus)}
                  className={`rounded-2xl border p-3.5 text-left transition ${
                    activeBus?.id === bus.id
                      ? 'border-[#0F766E] bg-teal-50/40 ring-1 ring-teal-300'
                      : 'border-[#E6E4DD] bg-white hover:border-[#0D9488]/60'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 font-mono text-xs font-bold text-[#18181B]">
                      <Bus className="h-3.5 w-3.5 text-[#0F766E]" /> {bus.bus_number}
                    </span>
                    <span
                      className={`rounded px-2 py-0.5 font-mono text-[10px] font-bold ${
                        bus.status === 'delayed'
                          ? 'bg-rose-100 text-rose-800'
                          : 'bg-emerald-100 text-emerald-800'
                      }`}
                    >
                      {bus.status.toUpperCase()} {bus.delay_minutes > 0 ? `+${bus.delay_minutes}m` : ''}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600">
                    Next: <b className="text-[#18181B]">{bus.next_stop_name || 'N/A'}</b> ({bus.eta_next_stop_minutes ?? '?'} min)
                  </p>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Route List & Stop-by-Stop Timeline Column (bottom-sheet style below map on mobile, left 5 cols on desktop) */}
        <div className="order-2 space-y-4 lg:order-1 lg:col-span-5 xl:col-span-4">
          <div className="rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  loadRoutes(e.target.value);
                }}
                placeholder="Search route # or stop (e.g. 222, Kanuru, KLU)..."
                className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] py-2 pl-9 pr-3 text-xs font-medium text-[#18181B] focus:border-[#0D9488] focus:bg-white focus:outline-none"
              />
            </div>

            {loading ? (
              <div className="mt-3">
                <LoadingState rows={2} />
              </div>
            ) : (
              <div className="mt-3 space-y-2 max-h-56 overflow-y-auto pr-1">
                {routes.map((r) => {
                  const active = selectedRoute?.id === r.id;
                  return (
                    <div
                      key={r.id}
                      onClick={() => handleSelectRoute(r)}
                      className={`cursor-pointer rounded-xl border p-3 transition ${
                        active
                          ? 'border-[#0F766E] bg-teal-50/50'
                          : 'border-[#E6E4DD] hover:bg-[#F8F7F4]'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="rounded-md bg-[#18181B] px-2 py-0.5 font-mono text-[11px] font-bold text-white">
                          {r.route_number}
                        </span>
                        <Link
                          to={`/buses/routes/${r.id}`}
                          onClick={(e) => e.stopPropagation()}
                          className="text-[11px] font-semibold text-[#0F766E] hover:underline"
                        >
                          Full Details →
                        </Link>
                      </div>
                      <p className="mt-1.5 text-xs font-bold text-[#18181B]">{r.route_name}</p>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        {r.stops?.length || 0} stops • {r.schedule_summary}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {nearbyStops.length > 0 && (
            <div className="rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft">
              <h3 className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                Nearby Bus Stops
              </h3>
              <div className="mt-2 space-y-1.5">
                {nearbyStops.slice(0, 5).map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => handleSelectStop(s)}
                    className="flex w-full items-center justify-between rounded-xl bg-[#F8F7F4] px-3 py-2 text-left text-xs hover:bg-[#F1EFEA]"
                  >
                    <span className="font-semibold text-[#18181B]">{s.stop_name}</span>
                    <span className="font-mono text-[10px] text-slate-500">{s.stop_code}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Complete Bus Details & Stop-by-Stop Vertical Timeline */}
          <BusDetailsPanel
            route={selectedRoute}
            bus={activeBus}
            onSelectStop={handleSelectStop}
          />
        </div>
      </div>
    </div>
  );
}
