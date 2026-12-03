import React, { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CheckCircle2, KeyRound, Navigation, ShieldAlert, Star, XCircle } from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import RouteMap from '../components/RouteMap';
import RiderProfileCard from '../components/RiderProfileCard';
import LiveTrackingPanel from '../components/LiveTrackingPanel';
import EditorialPageBanner from '../components/EditorialPageBanner';
import { ErrorState, LoadingState } from '../components/StateViews';

export default function RideDetailsAndTrackingPage() {
  const { rideId } = useParams();
  const { user } = useAuth();
  const [ride, setRide] = useState(null);
  const [tracking, setTracking] = useState(null);
  const [otpInput, setOtpInput] = useState('');
  const [ratingVal, setRatingVal] = useState(5);
  const [ratingComment, setRatingComment] = useState('');
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const wsRef = useRef(null);

  const loadRideAndLocation = async () => {
    try {
      const [rideRes, locRes] = await Promise.all([
        api.get(`/api/rides/${rideId}`),
        api.get(`/api/location/${rideId}`).catch(() => ({ data: null })),
      ]);
      setRide(rideRes.data);
      if (locRes.data) setTracking(locRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not load ride details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRideAndLocation();
    const token = localStorage.getItem('campusmove_token');
    if (token) {
      const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
      const ws = new WebSocket(`${proto}://${window.location.host}/ws/rides/${rideId}?token=${encodeURIComponent(token)}`);
      ws.onmessage = (evt) => {
        try {
          const data = JSON.parse(evt.data);
          setTracking((prev) => ({
            ...(prev || {}),
            rider_current_lat: data.latitude,
            rider_current_lng: data.longitude,
            remaining_km: data.remaining_km,
            eta_minutes: data.eta_minutes,
            last_updated: data.last_updated,
            sharing_active: true,
          }));
        } catch {}
      };
      wsRef.current = ws;
    }
    const poll = setInterval(loadRideAndLocation, 6000);
    return () => {
      clearInterval(poll);
      if (wsRef.current) wsRef.current.close();
    };
  }, [rideId]);

  const performAction = async (fn, successMsg) => {
    setError('');
    setMsg('');
    try {
      await fn();
      setMsg(successMsg);
      await loadRideAndLocation();
    } catch (err) {
      setError(err.response?.data?.detail || 'Action failed.');
    }
  };

  const pushRiderGPS = (simulateStep = false) => {
    const sendCoords = (lat, lng) =>
      performAction(
        () => api.post('/api/location/update', { ride_id: Number(rideId), latitude: lat, longitude: lng, speed_kmh: 32 }),
        'Live GPS coordinates transmitted!'
      );

    if (simulateStep || !navigator.geolocation) {
      const curLat = tracking?.rider_current_lat ?? ride.pickup_lat;
      const curLng = tracking?.rider_current_lng ?? ride.pickup_lng;
      const targetLat = ride.status === 'in_progress' ? ride.drop_lat : ride.pickup_lat;
      const targetLng = ride.status === 'in_progress' ? ride.drop_lng : ride.pickup_lng;
      const nextLat = curLat + (targetLat - curLat) * 0.35;
      const nextLng = curLng + (targetLng - curLng) * 0.35;
      sendCoords(Number(nextLat.toFixed(6)), Number(nextLng.toFixed(6)));
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (pos) => sendCoords(pos.coords.latitude, pos.coords.longitude),
      () => pushRiderGPS(true),
      { timeout: 3500 }
    );
  };

  if (loading) return <LoadingState rows={3} />;
  if (!ride) return <ErrorState message={error || 'Ride not found.'} />;

  const isRider = user?.role === 'rider';
  const isStudent = user?.role === 'student';

  return (
    <div className="space-y-5">
      <EditorialPageBanner
        eyebrow={`RIDE #${ride.id} • LIVE TRACKING`}
        title={`${ride.pickup_address} → ${ride.drop_address}`}
        subtitle={`Checkpoint: ${ride.matched_checkpoint_name || 'Direct'} • Match Score: ${ride.matching_score}% • ${ride.is_paid ? `₹${ride.estimated_cost} (Demo Share)` : 'FREE Ride'}`}
        badge={
          <span className="rounded-full border border-emerald-400/40 bg-emerald-500/20 px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase text-emerald-200">
            {ride.status.replace('_', ' ')}
          </span>
        }
        actions={
          <Link
            to="/sos"
            className="inline-flex items-center gap-1.5 border border-rose-400/50 bg-rose-500/25 px-4 py-2 text-xs font-bold text-rose-100 backdrop-blur transition hover:bg-rose-600 hover:text-white"
          >
            <ShieldAlert className="h-4 w-4" /> Safety &amp; SOS
          </Link>
        }
      />

      {msg && <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-900">{msg}</div>}
      {error && <ErrorState message={error} />}

      <div className="grid gap-5 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-5">
          <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft space-y-3">
            <RiderProfileCard
              riderName={ride.rider_name || 'Rider'}
              verified={ride.rider_verified}
              rating={ride.rider_rating}
              vehicleType={ride.vehicle_type || 'car'}
              vehicleModel={ride.vehicle_model || 'Vehicle'}
              registrationNumber={ride.vehicle_registration || ''}
            />
            <p className="border-t border-[#F1EFEA] pt-2.5 text-xs text-slate-600">
              Student Passenger: <b className="text-[#18181B]">{ride.student_name}</b>
            </p>
          </div>

          <LiveTrackingPanel ride={ride} tracking={tracking} />

          {isStudent && ride.student_otp && (
            <div className="rounded-2xl border border-emerald-300 bg-emerald-50/80 p-5 text-center shadow-soft">
              <KeyRound className="mx-auto h-5 w-5 text-emerald-700" />
              <p className="mt-1 text-[11px] font-bold uppercase tracking-wider text-emerald-900">
                Pickup Verification OTP
              </p>
              <p className="mt-2 font-mono text-3xl font-extrabold tracking-[0.28em] text-emerald-800">
                {ride.student_otp}
              </p>
              <p className="mt-1 text-[11px] text-emerald-800">
                Share this code verbally with your rider at the pickup checkpoint.
              </p>
            </div>
          )}

          {isRider && (
            <div className="space-y-3 rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
              <h3 className="font-display text-sm font-bold text-[#18181B]">Rider Operations</h3>
              {ride.status === 'requested' && (
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => performAction(() => api.post(`/api/rides/${ride.id}/accept`), 'Ride accepted & OTP generated!')}
                    className="flex-1 rounded-xl bg-[#0F766E] py-2.5 text-xs font-bold text-white hover:bg-[#115E59]"
                  >
                    Accept Ride
                  </button>
                  <button
                    type="button"
                    onClick={() => performAction(() => api.post(`/api/rides/${ride.id}/reject`, { reason: 'Unavailable' }), 'Ride declined.')}
                    className="flex-1 rounded-xl border border-rose-200 bg-rose-50 py-2.5 text-xs font-bold text-rose-700"
                  >
                    Decline
                  </button>
                </div>
              )}

              {ride.status === 'accepted' && (
                <div className="space-y-2">
                  <label className="block text-xs font-semibold text-slate-700">Verify Student Pickup OTP</label>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={otpInput}
                      onChange={(e) => setOtpInput(e.target.value)}
                      placeholder="6-digit OTP"
                      className="flex-1 rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 font-mono text-sm"
                    />
                    <button
                      type="button"
                      onClick={() =>
                        performAction(
                          () => api.post('/api/safety/verify-otp', { ride_id: ride.id, otp_code: otpInput }),
                          'OTP verified! Ready to start ride.'
                        )
                      }
                      className="rounded-xl bg-[#0F766E] px-4 py-2 text-xs font-bold text-white"
                    >
                      Verify
                    </button>
                  </div>
                </div>
              )}

              {ride.status === 'otp_verified' && (
                <button
                  type="button"
                  onClick={() => performAction(() => api.post(`/api/rides/${ride.id}/start`), 'Ride started!')}
                  className="w-full rounded-xl bg-[#0F766E] py-2.5 text-xs font-bold text-white"
                >
                  Start Ride
                </button>
              )}

              {['accepted', 'otp_verified', 'in_progress'].includes(ride.status) && (
                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => pushRiderGPS(false)}
                    className="inline-flex items-center justify-center gap-1 rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] py-2 text-xs font-bold text-[#18181B]"
                  >
                    <Navigation className="h-3.5 w-3.5 text-[#0F766E]" /> Device GPS
                  </button>
                  <button
                    type="button"
                    onClick={() => pushRiderGPS(true)}
                    className="rounded-xl border border-teal-200 bg-teal-50 py-2 text-xs font-bold text-[#0F766E]"
                  >
                    Step Demo GPS
                  </button>
                </div>
              )}

              {['otp_verified', 'in_progress'].includes(ride.status) && (
                <button
                  type="button"
                  onClick={() => performAction(() => api.post(`/api/rides/${ride.id}/complete`), 'Ride completed & GPS sharing stopped.')}
                  className="w-full rounded-xl bg-[#18181B] py-2.5 text-xs font-bold text-white"
                >
                  <CheckCircle2 className="mr-1 inline h-4 w-4" /> Complete Ride
                </button>
              )}
            </div>
          )}

          {['requested', 'accepted', 'otp_verified'].includes(ride.status) && (
            <button
              type="button"
              onClick={() =>
                performAction(() => api.post(`/api/rides/${ride.id}/cancel`, { reason: 'Schedule change' }), 'Ride cancelled.')
              }
              className="flex w-full items-center justify-center gap-1.5 rounded-xl border border-rose-200 bg-white py-2 text-xs font-semibold text-rose-700 hover:bg-rose-50"
            >
              <XCircle className="h-4 w-4" /> Cancel Ride
            </button>
          )}

          {ride.status === 'completed' && (
            <div className="space-y-3 rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
              <h3 className="flex items-center gap-1.5 font-display text-sm font-bold text-[#18181B]">
                <Star className="h-4 w-4 text-amber-500" /> Rate &amp; Review Ride
              </h3>
              <select
                value={ratingVal}
                onChange={(e) => setRatingVal(Number(e.target.value))}
                className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              >
                {[5, 4, 3, 2, 1].map((n) => (
                  <option key={n} value={n}>{n} Star{n > 1 ? 's' : ''}</option>
                ))}
              </select>
              <textarea
                rows={2}
                placeholder="Share feedback..."
                value={ratingComment}
                onChange={(e) => setRatingComment(e.target.value)}
                className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
              <button
                type="button"
                onClick={() =>
                  performAction(
                    () => api.post('/api/safety/ratings', { ride_id: ride.id, rating: ratingVal, comment: ratingComment }),
                    'Thank you for rating your journey!'
                  )
                }
                className="w-full rounded-xl bg-amber-600 py-2 text-xs font-bold text-white hover:bg-amber-700"
              >
                Submit Review
              </button>
            </div>
          )}
        </div>

        <div className="lg:col-span-7">
          <RouteMap
            height="540px"
            center={[ride.pickup_lat, ride.pickup_lng]}
            zoom={13}
            pickupPoint={{ lat: ride.pickup_lat, lng: ride.pickup_lng, name: ride.pickup_address }}
            dropPoint={{ lat: ride.drop_lat, lng: ride.drop_lng, name: ride.drop_address }}
            riderPosition={
              tracking?.rider_current_lat
                ? { lat: tracking.rider_current_lat, lng: tracking.rider_current_lng, updated: tracking.last_updated }
                : null
            }
            riderVehicleType={ride.vehicle_type || 'car'}
            breadcrumbs={tracking?.breadcrumbs || []}
            fitBoundsPoints={[
              [ride.pickup_lat, ride.pickup_lng],
              [ride.drop_lat, ride.drop_lng],
            ]}
          />
        </div>
      </div>
    </div>
  );
}
