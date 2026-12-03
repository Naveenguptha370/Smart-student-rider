import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  Bus,
  Car,
  Compass,
  MapPin,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import DisruptionNotice from '../components/DisruptionNotice';
import { LOCATION_PRESETS } from '../constants/locations';
import JourneySearch from '../components/JourneySearch';

export default function LandingPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [disruptions, setDisruptions] = useState([]);
  const [busCount, setBusCount] = useState(0);
  const [routeCount, setRouteCount] = useState(0);
  const [originIdx, setOriginIdx] = useState(1);
  const [destIdx, setDestIdx] = useState(4);
  const [travelDate, setTravelDate] = useState('2026-12-03');
  const [departureTime, setDepartureTime] = useState('08:30');
  const [preferredMode, setPreferredMode] = useState('any');

  useEffect(() => {
    api.get('/api/disruptions?active_only=true').then((r) => setDisruptions(r.data)).catch(() => {});
    api.get('/api/buses').then((r) => setBusCount(r.data?.length || 0)).catch(() => {});
    api.get('/api/buses/routes').then((r) => setRouteCount(r.data?.length || 0)).catch(() => {});
  }, []);

  const dashboardRoute =
    user?.role === 'admin'
      ? '/admin/dashboard'
      : user?.role === 'rider'
      ? '/rider/dashboard'
      : '/student/dashboard';

  const handleQuickPlan = () => {
    if (user?.role === 'student') {
      navigate('/student/dashboard', {
        state: { originIdx, destIdx, departureTime, preferredMode },
      });
    } else {
      navigate('/rides/search', {
        state: { originIdx, destIdx, departureTime, preferredMode },
      });
    }
  };

  const scrollToPlanner = () => {
    document.getElementById('planner-section')?.scrollIntoView({ behavior: 'smooth' });
  };

  return (
    <div className="min-h-screen bg-[#F8F7F4] text-[#18181B]">
      {/* FULL-BLEED ARCHITECTURAL EDITORIAL HERO (Inspired by Screenshot 3) */}
      <section className="relative flex min-h-[86vh] w-full items-center justify-center overflow-hidden bg-slate-950 text-white">
        {/* Animated Ken Burns Architectural Backdrop */}
        <img
          src="/hero-campus.jpg"
          alt="Contemporary smart university transit plaza at golden hour"
          className="animate-kenburns absolute inset-0 h-full w-full object-cover object-center opacity-85"
        />
        {/* Atmospheric Dusk Gradient Overlay */}
        <div className="absolute inset-0 bg-gradient-to-b from-slate-950/60 via-slate-900/35 to-slate-950/80" />

        {/* Subtle Top-Right Floating Live Telemetry Pill */}
        <div className="animate-float absolute right-6 top-6 z-20 hidden items-center gap-3 rounded-full border border-white/25 bg-slate-950/45 px-4 py-2 text-xs backdrop-blur-md md:flex">
          <span className="relative flex h-2 w-2">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
            <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-400" />
          </span>
          <span className="font-mono text-[11px] tracking-wide text-white/90">
            {routeCount || 4} CORRIDORS • {busCount || 4} BUS UNITS (DEMO) • {LOCATION_PRESETS.length} STOPS &amp; COLLEGES
          </span>
        </div>

        {/* Centered Editorial Typography & Hairline Ghost Buttons */}
        <div className="relative z-10 mx-auto max-w-4xl px-6 text-center">
          <p className="animate-fade-up font-mono text-[11px] font-semibold uppercase tracking-[0.28em] text-emerald-300/95">
            CampusMove AI • Vijayawada – Amaravati – Guntur
          </p>

          <h1 className="animate-fade-up-delay-1 mt-4 font-serif text-4xl font-semibold uppercase leading-[1.12] tracking-[0.04em] text-white sm:text-6xl">
            Smart Student Transit.
            <span className="block font-normal italic text-white/95">
              Effortless Campus Mobility.
            </span>
          </h1>

          <p className="animate-fade-up-delay-2 mx-auto mt-5 max-w-2xl text-sm font-normal leading-relaxed text-white/85 sm:text-base">
            Track public bus corridors stop-by-stop, discover verified bike &amp; car commuters along overlapping checkpoints,
            and travel safely with OTP pickup verification and SOS protection.
          </p>

          <div className="animate-fade-up-delay-3 mt-8 flex flex-wrap items-center justify-center gap-3.5">
            {user ? (
              <Link
                to={dashboardRoute}
                className="inline-flex items-center gap-2 border border-white/75 bg-white/10 px-7 py-3 text-xs font-semibold uppercase tracking-[0.2em] text-white backdrop-blur-sm transition duration-300 hover:bg-white hover:text-slate-950"
              >
                Open Mobility Hub <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <Link
                to="/register/student"
                className="inline-flex items-center gap-2 border border-white/75 bg-white/10 px-7 py-3 text-xs font-semibold uppercase tracking-[0.2em] text-white backdrop-blur-sm transition duration-300 hover:bg-white hover:text-slate-950"
              >
                Get Started <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            )}
            <Link
              to="/buses"
              className="inline-flex items-center gap-2 border border-white/40 bg-slate-950/35 px-7 py-3 text-xs font-semibold uppercase tracking-[0.2em] text-white backdrop-blur-sm transition duration-300 hover:border-white hover:bg-white/15"
            >
              Public Bus Map
            </Link>
            <Link
              to="/rides/search"
              className="inline-flex items-center gap-2 border border-emerald-400/60 bg-emerald-950/40 px-7 py-3 text-xs font-semibold uppercase tracking-[0.2em] text-emerald-200 backdrop-blur-sm transition duration-300 hover:bg-emerald-500 hover:text-slate-950"
            >
              Find Ride
            </Link>
          </div>
        </div>

        {/* Animated Scroll Indicator (Matching Screenshot 3) */}
        <button
          type="button"
          onClick={scrollToPlanner}
          aria-label="Scroll to journey planner"
          className="group absolute bottom-7 left-1/2 z-20 flex -translate-x-1/2 flex-col items-center gap-2 text-white/80 transition hover:text-white"
        >
          <span className="flex h-9 w-5 items-start justify-center rounded-full border border-white/70 p-1">
            <span className="animate-scroll-dot h-2 w-1 rounded-full bg-white" />
          </span>
          <span className="font-mono text-[9px] uppercase tracking-[0.22em] opacity-75 group-hover:opacity-100">
            Scroll
          </span>
        </button>
      </section>

      {/* BELOW THE FOLD: PLANNER & ANIMATED CORRIDOR SHOWCASE */}
      <div id="planner-section" className="mx-auto max-w-[1320px] space-y-10 px-4 py-12 sm:px-6 lg:px-8">
        <DisruptionNotice disruptions={disruptions} compact />

        {/* Overlapping / Clean Journey Search */}
        <section className="space-y-3">
          <div className="flex flex-wrap items-end justify-between gap-2">
            <div>
              <p className="font-mono text-[11px] font-bold uppercase tracking-[0.18em] text-[#0F766E]">
                Multi-Modal Planner
              </p>
              <h2 className="font-display text-2xl font-extrabold text-[#18181B]">
                Where are you heading?
              </h2>
            </div>
            <span className="text-xs text-slate-500">
              Includes KL University, VIT-AP, VR Siddhartha, PVPSIT, SRM AP, Andhra Loyola, Potti Sriramulu College &amp; more
            </span>
          </div>

          <JourneySearch
            originIdx={originIdx}
            destIdx={destIdx}
            onChangeOrigin={setOriginIdx}
            onChangeDest={setDestIdx}
            onSwap={() => {
              setOriginIdx(destIdx);
              setDestIdx(originIdx);
            }}
            travelDate={travelDate}
            onChangeDate={setTravelDate}
            departureTime={departureTime}
            onChangeTime={setDepartureTime}
            preferredMode={preferredMode}
            onChangeMode={setPreferredMode}
            onSearch={handleQuickPlan}
            compact
          />
        </section>

        {/* Animated Corridor Flow Strip */}
        <section className="overflow-hidden rounded-3xl border border-[#E6E4DD] bg-white p-6 shadow-soft sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-bold uppercase tracking-wider text-[#0F766E]">
                <Sparkles className="h-3.5 w-3.5" /> Live Corridor Network
              </span>
              <h3 className="mt-1 font-display text-xl font-extrabold text-[#18181B]">
                Seamless Transfers Across Public Buses &amp; Verified Riders
              </h3>
            </div>
            <Link
              to="/login"
              className="rounded-xl bg-[#18181B] px-4 py-2 text-xs font-bold text-white transition hover:bg-slate-800"
            >
              Sign In with Demo Accounts
            </Link>
          </div>

          {/* Animated SVG Transit Route Flow */}
          <div className="relative mt-6 overflow-x-auto pb-2">
            <div className="relative min-w-[680px] rounded-2xl border border-[#E6E4DD] bg-[#F8F7F4] p-5">
              <svg className="pointer-events-none absolute left-10 right-10 top-[34px] h-4 w-[calc(100%-5rem)]" preserveAspectRatio="none">
                <line
                  x1="0"
                  y1="8"
                  x2="100%"
                  y2="8"
                  stroke="#0D9488"
                  strokeWidth="2.5"
                  className="animate-route-dash"
                />
              </svg>
              <div className="relative z-10 grid grid-cols-5 gap-3 text-center">
                {[
                  ['PNBS Vijayawada', 'Origin Hub'],
                  ['Potti Sriramulu / Kothapeta', 'College Stop'],
                  ['Benz Circle', 'Interchange'],
                  ['Tadepalli / Kanuru', 'Checkpoint'],
                  ['KL Univ / VIT-AP / VRSEC', 'Campus Gate'],
                ].map(([title, sub], i) => (
                  <div key={title} className="flex flex-col items-center">
                    <div
                      className={`flex h-7 w-7 items-center justify-center rounded-full border-2 text-[11px] font-bold shadow-soft transition duration-300 hover:scale-110 ${
                        i === 0 || i === 4
                          ? 'border-white bg-[#0F766E] text-white'
                          : 'border-[#0F766E] bg-white text-[#0F766E]'
                      }`}
                    >
                      {i + 1}
                    </div>
                    <p className="mt-2 text-xs font-bold text-[#18181B]">{title}</p>
                    <p className="font-mono text-[10px] uppercase text-slate-500">{sub}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* 4 Mobility Pillars with Smooth Hover Transitions */}
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              {
                icon: Bus,
                title: 'Stop-by-Stop Bus Map',
                desc: 'Road-snapped OpenStreetMap routes with complete vertical stop timelines and SIMULATED_DEMO telemetry.',
                to: '/buses',
              },
              {
                icon: MapPin,
                title: 'Checkpoint Matching',
                desc: 'Calculates overlapping rider segments, detour distance, and directional compatibility (0–100 score).',
                to: '/rides/search',
              },
              {
                icon: Compass,
                title: 'Multi-Modal Planner',
                desc: 'Ranks Fastest, Lowest Fare, Fewest Transfers, and transfer bus combinations side by side.',
                to: user ? dashboardRoute : '/login',
              },
              {
                icon: ShieldCheck,
                title: 'OTP, Live GPS & SOS',
                desc: 'Admin-verified vehicles, 6-digit ride-start OTPs, WebSocket tracking, and confirmed SOS alerts.',
                to: user ? '/sos' : '/register/rider',
              },
            ].map((card) => {
              const Icon = card.icon;
              return (
                <Link
                  key={card.title}
                  to={card.to}
                  className="group rounded-2xl border border-[#E6E4DD] bg-[#F8F7F4] p-5 transition duration-300 hover:-translate-y-1 hover:border-[#0D9488] hover:bg-white hover:shadow-panel"
                >
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white text-[#0F766E] shadow-soft transition duration-300 group-hover:bg-[#0F766E] group-hover:text-white">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h4 className="mt-3.5 font-display text-sm font-bold text-[#18181B]">{card.title}</h4>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600">{card.desc}</p>
                </Link>
              );
            })}
          </div>
        </section>
      </div>
    </div>
  );
}
