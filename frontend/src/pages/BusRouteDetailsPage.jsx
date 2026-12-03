import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Car } from 'lucide-react';
import api from '../services/api';
import RouteMap from '../components/RouteMap';
import BusDetailsPanel from '../components/BusDetailsPanel';
import RideMatchCard from '../components/RideMatchCard';
import { LoadingState } from '../components/StateViews';

export default function BusRouteDetailsPage() {
  const { routeId } = useParams();
  const [route, setRoute] = useState(null);
  const [buses, setBuses] = useState([]);
  const [altRides, setAltRides] = useState([]);
  const [focusTarget, setFocusTarget] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get('/api/buses/routes'), api.get('/api/buses/live?advance_demo=false')])
      .then(([routesRes, busesRes]) => {
        const found = routesRes.data.find((r) => String(r.id) === String(routeId));
        setRoute(found || null);
        setBuses((busesRes.data.buses || []).filter((b) => String(b.route_id) === String(routeId)));

        if (found && found.stops?.length >= 2) {
          const ordered = [...found.stops].sort((a, b) => a.stop_order - b.stop_order);
          const first = ordered[0];
          const last = ordered[ordered.length - 1];
          return api.get('/api/rides/matches', {
            params: {
              pickup_lat: first.latitude,
              pickup_lng: first.longitude,
              drop_lat: last.latitude,
              drop_lng: last.longitude,
              disruption_mode: true,
            },
          });
        }
        return null;
      })
      .then((matchRes) => {
        if (matchRes) setAltRides(matchRes.data || []);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [routeId]);

  if (loading) return <LoadingState rows={3} />;
  if (!route) {
    return (
      <div className="py-12 text-center">
        <p className="text-sm font-semibold text-slate-700">Bus route not found.</p>
        <Link to="/buses" className="mt-2 inline-block text-xs font-semibold text-[#0F766E] hover:underline">
          ← Back to Public Bus Explorer
        </Link>
      </div>
    );
  }

  const fitPoints = (route.stops || []).map((s) => [s.latitude, s.longitude]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/buses" className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#0F766E] hover:underline">
          <ArrowLeft className="h-4 w-4" /> Back to Public Bus Explorer
        </Link>
        <Link
          to="/rides/search"
          className="inline-flex items-center gap-1.5 rounded-xl bg-[#0F766E] px-4 py-2 text-xs font-bold text-white hover:bg-[#115E59]"
        >
          <Car className="h-3.5 w-3.5" /> Compare Community Rides
        </Link>
      </div>

      <div className="grid gap-5 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <BusDetailsPanel
            route={route}
            bus={buses[0] || null}
            onSelectStop={(s) => setFocusTarget({ lat: s.latitude, lng: s.longitude, zoom: 15 })}
          />
        </div>
        <div className="space-y-5 lg:col-span-7">
          <RouteMap
            height="460px"
            busRoutes={[route]}
            selectedRouteId={route.id}
            buses={buses}
            stops={route.stops || []}
            activeStopOrder={buses[0]?.current_stop_order}
            focusTarget={focusTarget}
            fitBoundsPoints={fitPoints.length >= 2 ? fitPoints : null}
          />

          <div className="space-y-3">
            <h3 className="font-display text-sm font-extrabold text-[#18181B]">
              Overlapping Community Riders on This Corridor ({altRides.length})
            </h3>
            {altRides.length === 0 ? (
              <p className="rounded-2xl border border-[#E6E4DD] bg-white p-4 text-xs text-slate-500">
                No verified community riders currently overlap this exact corridor.
              </p>
            ) : (
              altRides.map((m) => <RideMatchCard key={m.community_route_id} match={m} />)
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
