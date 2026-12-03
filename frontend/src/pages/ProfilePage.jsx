import React, { useEffect, useState } from 'react';
import { Bookmark, PhoneCall, Plus, Shield, Trash2, UserCircle } from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import { LOCATION_PRESETS } from '../constants/locations';
import EditorialPageBanner from '../components/EditorialPageBanner';

export default function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [contacts, setContacts] = useState([]);
  const [corridors, setCorridors] = useState([]);
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || '',
    phone: user?.phone || '',
    location_consent: user?.location_consent ?? true,
    college_name: '',
    homeIdx: 1,
    destIdx: 4,
    license_number: '',
  });
  const [corridorForm, setCorridorForm] = useState({
    label: 'Home to College',
    originIdx: 1,
    destIdx: 4,
    preferred_mode: 'any',
    preferred_time: '08:30',
  });
  const [contactForm, setContactForm] = useState({
    contact_name: '',
    relationship: 'Parent',
    phone: '',
    email: '',
  });
  const [notifPrefs, setNotifPrefs] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('campusmove_notif_prefs') || '{"disruptions":true,"rideUpdates":true}');
    } catch {
      return { disruptions: true, rideUpdates: true };
    }
  });
  const [msg, setMsg] = useState('');

  const loadAll = async () => {
    const [cRes, corRes] = await Promise.all([
      api.get('/api/safety/contacts'),
      api.get('/api/students/corridors'),
    ]);
    setContacts(cRes.data);
    setCorridors(corRes.data);

    if (user?.role === 'student') {
      const sRes = await api.get('/api/students/profile');
      setProfileForm((p) => ({ ...p, college_name: sRes.data.college_name || '' }));
    } else if (user?.role === 'rider') {
      const rRes = await api.get('/api/riders/profile');
      setProfileForm((p) => ({ ...p, license_number: rRes.data.license_number || '' }));
    }
  };

  useEffect(() => {
    loadAll().catch(() => {});
  }, [user?.role]);

  const saveProfile = async (e) => {
    e.preventDefault();
    setMsg('');
    if (user.role === 'student') {
      const home = LOCATION_PRESETS[profileForm.homeIdx];
      const dest = LOCATION_PRESETS[profileForm.destIdx];
      await api.put('/api/students/profile', {
        full_name: profileForm.full_name,
        phone: profileForm.phone,
        location_consent: profileForm.location_consent,
        college_name: profileForm.college_name,
        home_address: home.name,
        home_lat: home.lat,
        home_lng: home.lng,
        destination_address: dest.name,
        destination_lat: dest.lat,
        destination_lng: dest.lng,
      });
    } else if (user.role === 'rider') {
      await api.put('/api/riders/profile', {
        full_name: profileForm.full_name,
        phone: profileForm.phone,
        location_consent: profileForm.location_consent,
        license_number: profileForm.license_number,
      });
    }
    localStorage.setItem('campusmove_notif_prefs', JSON.stringify(notifPrefs));
    await refreshUser();
    setMsg('Profile, privacy & commute preferences saved!');
  };

  const addCorridor = async (e) => {
    e.preventDefault();
    const o = LOCATION_PRESETS[corridorForm.originIdx];
    const d = LOCATION_PRESETS[corridorForm.destIdx];
    await api.post('/api/students/corridors', {
      label: corridorForm.label,
      origin_address: o.name,
      origin_lat: o.lat,
      origin_lng: o.lng,
      destination_address: d.name,
      destination_lat: d.lat,
      destination_lng: d.lng,
      preferred_mode: corridorForm.preferred_mode,
      preferred_time: corridorForm.preferred_time,
    });
    loadAll();
  };

  const deleteCorridor = async (id) => {
    await api.delete(`/api/students/corridors/${id}`);
    loadAll();
  };

  const addContact = async (e) => {
    e.preventDefault();
    await api.post('/api/safety/contacts', { ...contactForm, email: contactForm.email || null });
    setContactForm({ contact_name: '', relationship: 'Parent', phone: '', email: '' });
    loadAll();
  };

  const removeContact = async (id) => {
    await api.delete(`/api/safety/contacts/${id}`);
    loadAll();
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <EditorialPageBanner
        eyebrow="PERSONALIZATION & SAFETY"
        title="Profile, Saved Corridors & Privacy"
        subtitle="Manage your regular commute corridors, GPS consent, notification rules, and trusted emergency contacts."
      />

      {msg && (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-900">
          {msg}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Profile & Privacy */}
        <form onSubmit={saveProfile} className="space-y-4 rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <UserCircle className="h-4 w-4 text-[#0F766E]" /> Identity &amp; Preferences
          </h2>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-600">Full Name</label>
              <input
                type="text"
                value={profileForm.full_name}
                onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Phone</label>
              <input
                type="text"
                value={profileForm.phone}
                onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
            </div>
          </div>

          {user?.role === 'student' && (
            <>
              <div>
                <label className="block text-xs font-semibold text-slate-600">College / University</label>
                <input
                  type="text"
                  value={profileForm.college_name}
                  onChange={(e) => setProfileForm({ ...profileForm, college_name: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
                />
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-semibold text-slate-600">Primary Home</label>
                  <select
                    value={profileForm.homeIdx}
                    onChange={(e) => setProfileForm({ ...profileForm, homeIdx: Number(e.target.value) })}
                    className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-2.5 py-2 text-xs"
                  >
                    {LOCATION_PRESETS.map((l, i) => (
                      <option key={l.name} value={i}>{l.name}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600">Primary Campus</label>
                  <select
                    value={profileForm.destIdx}
                    onChange={(e) => setProfileForm({ ...profileForm, destIdx: Number(e.target.value) })}
                    className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-2.5 py-2 text-xs"
                  >
                    {LOCATION_PRESETS.map((l, i) => (
                      <option key={l.name} value={i}>{l.name}</option>
                    ))}
                  </select>
                </div>
              </div>
            </>
          )}

          {user?.role === 'rider' && (
            <div>
              <label className="block text-xs font-semibold text-slate-600">Driving License</label>
              <input
                type="text"
                value={profileForm.license_number}
                onChange={(e) => setProfileForm({ ...profileForm, license_number: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
            </div>
          )}

          <div className="space-y-2 rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] p-3 text-xs">
            <p className="flex items-center gap-1.5 font-bold text-[#18181B]">
              <Shield className="h-3.5 w-3.5 text-[#0F766E]" /> Privacy &amp; Notification Settings
            </p>
            <label className="flex items-center gap-2 text-slate-600">
              <input
                type="checkbox"
                checked={profileForm.location_consent}
                onChange={(e) => setProfileForm({ ...profileForm, location_consent: e.target.checked })}
              />
              Consent to GPS location sharing during active rides &amp; SOS
            </label>
            <label className="flex items-center gap-2 text-slate-600">
              <input
                type="checkbox"
                checked={notifPrefs.disruptions}
                onChange={(e) => setNotifPrefs({ ...notifPrefs, disruptions: e.target.checked })}
              />
              Alert me when verified transit disruptions affect my corridors
            </label>
          </div>

          {user?.role !== 'admin' && (
            <button type="submit" className="w-full rounded-xl bg-[#0F766E] py-2.5 text-sm font-bold text-white hover:bg-[#115E59]">
              Save Profile Settings
            </button>
          )}
        </form>

        {/* Saved Corridors */}
        <div className="space-y-4 rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <Bookmark className="h-4 w-4 text-[#0F766E]" /> Saved Regular Corridors ({corridors.length})
          </h2>

          <form onSubmit={addCorridor} className="space-y-2.5 rounded-xl bg-[#F8F7F4] p-3.5 text-xs">
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                required
                placeholder="Label (e.g. Home -> Town)"
                value={corridorForm.label}
                onChange={(e) => setCorridorForm({ ...corridorForm, label: e.target.value })}
                className="rounded-xl border border-[#E6E4DD] bg-white px-3 py-2"
              />
              <select
                value={corridorForm.preferred_mode}
                onChange={(e) => setCorridorForm({ ...corridorForm, preferred_mode: e.target.value })}
                className="rounded-xl border border-[#E6E4DD] bg-white px-2.5 py-2"
              >
                <option value="any">Any Mode</option>
                <option value="bus">Public Bus</option>
                <option value="community">Community Ride</option>
              </select>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <select
                value={corridorForm.originIdx}
                onChange={(e) => setCorridorForm({ ...corridorForm, originIdx: Number(e.target.value) })}
                className="rounded-xl border border-[#E6E4DD] bg-white px-2 py-2"
              >
                {LOCATION_PRESETS.map((l, i) => <option key={l.name} value={i}>{l.name}</option>)}
              </select>
              <select
                value={corridorForm.destIdx}
                onChange={(e) => setCorridorForm({ ...corridorForm, destIdx: Number(e.target.value) })}
                className="rounded-xl border border-[#E6E4DD] bg-white px-2 py-2"
              >
                {LOCATION_PRESETS.map((l, i) => <option key={l.name} value={i}>{l.name}</option>)}
              </select>
            </div>
            <button type="submit" className="inline-flex items-center gap-1 rounded-xl bg-[#18181B] px-3 py-1.5 font-bold text-white">
              <Plus className="h-3.5 w-3.5" /> Add Commute Corridor
            </button>
          </form>

          <div className="space-y-2 max-h-48 overflow-y-auto">
            {corridors.length === 0 && <p className="text-xs text-slate-500">No saved corridors yet.</p>}
            {corridors.map((c) => (
              <div key={c.id} className="flex items-center justify-between rounded-xl border border-[#E6E4DD] px-3 py-2 text-xs">
                <div>
                  <p className="font-bold text-[#18181B]">{c.label}</p>
                  <p className="text-[11px] text-slate-500">
                    {c.origin_address.split(',')[0]} → {c.destination_address.split(',')[0]} ({c.preferred_mode})
                  </p>
                </div>
                <button type="button" onClick={() => deleteCorridor(c.id)} className="text-rose-600 hover:text-rose-800">
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Emergency Contacts */}
      <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
        <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
          <PhoneCall className="h-4 w-4 text-rose-600" /> Emergency Contacts ({contacts.length})
        </h2>
        <form onSubmit={addContact} className="mt-3 grid gap-2 sm:grid-cols-5">
          <input
            type="text"
            required
            placeholder="Contact Name"
            value={contactForm.contact_name}
            onChange={(e) => setContactForm({ ...contactForm, contact_name: e.target.value })}
            className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs"
          />
          <input
            type="text"
            required
            placeholder="Relationship"
            value={contactForm.relationship}
            onChange={(e) => setContactForm({ ...contactForm, relationship: e.target.value })}
            className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs"
          />
          <input
            type="text"
            required
            placeholder="Phone (+91...)"
            value={contactForm.phone}
            onChange={(e) => setContactForm({ ...contactForm, phone: e.target.value })}
            className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs"
          />
          <input
            type="email"
            placeholder="Email (optional)"
            value={contactForm.email}
            onChange={(e) => setContactForm({ ...contactForm, email: e.target.value })}
            className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs"
          />
          <button type="submit" className="rounded-xl bg-rose-600 px-3 py-2 text-xs font-bold text-white hover:bg-rose-700">
            Add Contact
          </button>
        </form>

        <div className="mt-3 grid gap-2 sm:grid-cols-3">
          {contacts.map((c) => (
            <div key={c.id} className="flex items-center justify-between rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-xs">
              <div>
                <p className="font-bold text-[#18181B]">{c.contact_name} ({c.relationship})</p>
                <p className="font-mono text-slate-600">{c.phone}</p>
              </div>
              <button type="button" onClick={() => removeContact(c.id)} className="text-rose-600 hover:text-rose-800">
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
