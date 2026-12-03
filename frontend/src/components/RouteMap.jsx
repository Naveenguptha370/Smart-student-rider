import React, { useEffect } from 'react';
import { MapContainer, Marker, Polyline, Popup, TileLayer, Tooltip, useMap, useMapEvents } from 'react-leaflet';
import { MAP_DEFAULT_CENTER } from '../constants/locations';
import {
  BikeRiderIcon,
  BusMarkerIcon,
  BusStopMarkerIcon,
  CarRiderIcon,
  DestinationMarkerIcon,
  OriginMarkerIcon,
  UserLocationMarkerIcon,
} from './MapIcons';

function MapClickHandler({ onMapClick }) {
  useMapEvents({
    click(e) {
      if (onMapClick) {
        onMapClick([e.latlng.lat, e.latlng.lng]);
      }
    },
  });
  return null;
}

function MapViewportController({ focusTarget, fitBoundsPoints }) {
  const map = useMap();

  useEffect(() => {
    if (focusTarget && focusTarget.lat != null && focusTarget.lng != null) {
      map.flyTo([focusTarget.lat, focusTarget.lng], focusTarget.zoom || 14, { duration: 0.75 });
    }
  }, [focusTarget?.lat, focusTarget?.lng, focusTarget?.zoom, map]);

  useEffect(() => {
    if (fitBoundsPoints && fitBoundsPoints.length >= 2) {
      map.fitBounds(fitBoundsPoints, { padding: [36, 36], maxZoom: 14, animate: true });
    }
  }, [JSON.stringify(fitBoundsPoints), map]);

  return null;
}

export function BusStopMarker({ stop, isActive = false, isTerminal = false, onSelectStop }) {
  return (
    <Marker
      position={[stop.latitude, stop.longitude]}
      icon={BusStopMarkerIcon(isActive, isTerminal)}
      eventHandlers={onSelectStop ? { click: () => onSelectStop(stop) } : undefined}
    >
      <Tooltip direction="top" offset={[0, -8]} opacity={0.95}>
        <span className="font-sans text-[11px] font-semibold text-slate-900">
          #{stop.stop_order} {stop.stop_name}
        </span>
      </Tooltip>
      <Popup>
        <div className="min-w-[160px] text-xs space-y-1">
          <p className="font-bold text-slate-900">{stop.stop_name}</p>
          <p className="font-mono text-[11px] text-slate-500">
            Stop #{stop.stop_order} • {stop.stop_code}
          </p>
          <p className="text-teal-700 font-medium">+{stop.scheduled_offset_minutes} min from origin</p>
        </div>
      </Popup>
    </Marker>
  );
}

export function BusMarker({ bus, selected = false, onSelectBus }) {
  if (bus.current_lat == null || bus.current_lng == null) return null;
  return (
    <Marker
      position={[bus.current_lat, bus.current_lng]}
      icon={BusMarkerIcon(bus.route_number, selected)}
      eventHandlers={onSelectBus ? { click: () => onSelectBus(bus) } : undefined}
    >
      <Popup>
        <div className="min-w-[200px] text-xs space-y-1.5">
          <div className="flex items-center justify-between gap-2">
            <span className="font-mono font-bold text-slate-900">{bus.bus_number}</span>
            <span className="rounded-md bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
              {bus.is_simulated ? 'SIMULATED DEMO' : bus.data_source}
            </span>
          </div>
          <p className="font-medium text-slate-700">{bus.route_name}</p>
          <div className="grid grid-cols-2 gap-1 rounded-lg bg-slate-50 p-2 text-[11px]">
            <span>Speed: <b>{bus.speed_kmh} km/h</b></span>
            <span>Load: <b>{bus.occupancy_level}</b></span>
          </div>
          {bus.next_stop_name && (
            <p className="text-teal-700 font-semibold">
              Next: {bus.next_stop_name} (~{bus.eta_next_stop_minutes ?? '?'} min)
            </p>
          )}
          <p className="text-[10px] text-slate-500">
            Status: {bus.status} {bus.delay_minutes > 0 ? `(+${bus.delay_minutes}m delay)` : ''}
            {bus.is_stale ? ' • STALE GPS' : ''}
          </p>
        </div>
      </Popup>
    </Marker>
  );
}

export function CommunityRiderMarker({ position, vehicleType = 'car', label = 'RIDER', subtitle = '' }) {
  if (!position || position.lat == null || position.lng == null) return null;
  const icon =
    vehicleType === 'bike' || vehicleType === 'scooter'
      ? BikeRiderIcon(label)
      : CarRiderIcon(label);
  return (
    <Marker position={[position.lat, position.lng]} icon={icon}>
      <Popup>
        <div className="text-xs space-y-0.5">
          <p className="font-bold text-slate-900">{subtitle || 'Verified Community Rider'}</p>
          {position.updated && <p className="text-slate-500">Updated: {position.updated}</p>}
        </div>
      </Popup>
    </Marker>
  );
}

export default function RouteMap({
  center = MAP_DEFAULT_CENTER,
  zoom = 12,
  height = '500px',
  busRoutes = [],
  selectedRouteId = null,
  buses = [],
  selectedBusId = null,
  stops = [],
  activeStopOrder = null,
  communityRoutes = [],
  journeySegments = [],
  pickupPoint = null,
  dropPoint = null,
  riderPosition = null,
  riderVehicleType = 'car',
  userLocation = null,
  breadcrumbs = [],
  focusTarget = null,
  fitBoundsPoints = null,
  onSelectBus = null,
  onSelectStop = null,
  onMapClick = null,
  showLegend = true,
}) {
  const routePalette = ['#0F766E', '#1E293B', '#059669', '#0369A1'];

  return (
    <div className="relative flex w-full flex-col overflow-hidden rounded-2xl border border-[#E6E4DD] bg-white shadow-soft">
      <div style={{ height }} className="relative w-full">
        <MapContainer center={center} zoom={zoom} className="h-full w-full" scrollWheelZoom={true}>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          <MapViewportController focusTarget={focusTarget} fitBoundsPoints={fitBoundsPoints} />
          {onMapClick && <MapClickHandler onMapClick={onMapClick} />}

          {/* Public Bus Road-Snapped Polylines */}
          {busRoutes.map((route, idx) => {
            let positions = [];
            if (route.polyline_json) {
              try {
                positions = JSON.parse(route.polyline_json);
              } catch {
                positions = [];
              }
            }
            if (positions.length < 2 && route.stops?.length >= 2) {
              positions = route.stops.map((s) => [s.latitude, s.longitude]);
            }
            if (positions.length < 2) return null;
            const isHighlighted = selectedRouteId == null || Number(selectedRouteId) === Number(route.id);
            return (
              <Polyline
                key={`br-${route.id}`}
                positions={positions}
                pathOptions={{
                  color: isHighlighted ? routePalette[idx % routePalette.length] : '#CBD5E1',
                  weight: isHighlighted ? 5 : 3,
                  opacity: isHighlighted ? 0.88 : 0.45,
                }}
              />
            );
          })}

          {/* Multi-Modal Journey Planner Segments */}
          {journeySegments.map((seg, idx) => {
            if (!seg.geometry || seg.geometry.length < 2) return null;
            const isWalk = seg.mode === 'walk';
            const isBus = seg.mode === 'public_bus';
            return (
              <Polyline
                key={`seg-${idx}`}
                positions={seg.geometry}
                pathOptions={{
                  color: isWalk ? '#64748B' : isBus ? '#0F766E' : '#059669',
                  weight: isWalk ? 3.5 : 5,
                  dashArray: isWalk ? '6, 8' : undefined,
                  opacity: 0.9,
                }}
              />
            );
          })}

          {/* Community Rider Route Polylines */}
          {communityRoutes.map((cr, idx) => {
            const pts = cr.route_geometry || [
              [cr.start_lat, cr.start_lng],
              ...(cr.checkpoints || []).map((c) => [c.latitude, c.longitude]),
              [cr.end_lat, cr.end_lng],
            ];
            if (!pts || pts.length < 2) return null;
            return (
              <Polyline
                key={`cr-${cr.id || cr.community_route_id || idx}`}
                positions={pts}
                pathOptions={{ color: '#059669', weight: 4, dashArray: '8, 6', opacity: 0.85 }}
              />
            );
          })}

          {/* Live Ride Breadcrumb Trail */}
          {breadcrumbs.length >= 2 && (
            <Polyline
              positions={breadcrumbs.map((b) => [b.lat, b.lng])}
              pathOptions={{ color: '#0F766E', weight: 4.5, opacity: 0.85 }}
            />
          )}

          {/* Ordered Public Bus Stops */}
          {stops.map((stop, idx) => (
            <BusStopMarker
              key={`stop-${stop.id}-${stop.stop_order}`}
              stop={stop}
              isActive={activeStopOrder != null && stop.stop_order === activeStopOrder}
              isTerminal={idx === 0 || idx === stops.length - 1}
              onSelectStop={onSelectStop}
            />
          ))}

          {/* Public Buses */}
          {buses.map((bus) => (
            <BusMarker
              key={`bus-${bus.id}`}
              bus={bus}
              selected={selectedBusId != null && Number(selectedBusId) === Number(bus.id)}
              onSelectBus={onSelectBus}
            />
          ))}

          {/* Origin & Destination Markers */}
          {pickupPoint && pickupPoint.lat != null && (
            <Marker position={[pickupPoint.lat, pickupPoint.lng]} icon={OriginMarkerIcon}>
              <Popup>
                <div className="text-xs font-semibold text-slate-900">
                  Origin: {pickupPoint.name || 'Pickup Point'}
                </div>
              </Popup>
            </Marker>
          )}
          {dropPoint && dropPoint.lat != null && (
            <Marker position={[dropPoint.lat, dropPoint.lng]} icon={DestinationMarkerIcon}>
              <Popup>
                <div className="text-xs font-semibold text-slate-900">
                  Destination: {dropPoint.name || 'Drop Point'}
                </div>
              </Popup>
            </Marker>
          )}

          {/* Active Community Rider */}
          {riderPosition && (
            <CommunityRiderMarker
              position={riderPosition}
              vehicleType={riderVehicleType}
              label="RIDER"
              subtitle="Live Community Rider"
            />
          )}

          {/* Current User GPS Position */}
          {userLocation && (
            <Marker position={[userLocation.lat, userLocation.lng]} icon={UserLocationMarkerIcon}>
              <Popup>
                <div className="text-xs font-semibold">Your Location</div>
              </Popup>
            </Marker>
          )}
        </MapContainer>
      </div>

      {showLegend && (
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-white/10 bg-[#101817] px-4 py-2.5 text-[11px] font-medium text-white/80">
          <span className="font-mono text-[10px] font-bold uppercase tracking-widest text-emerald-300">Legend</span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded bg-[#14B8A6]" /> Public Bus (Demo/Live)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full border-2 border-emerald-400 bg-white" /> Bus Stop
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" /> Community Bike/Car
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-0.5 w-4 border-t-2 border-dashed border-slate-400" /> Walking
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-teal-400" /> Origin
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-rose-500" /> Destination
          </span>
        </div>
      )}
    </div>
  );
}
