import React, { useEffect, useState } from 'react';
import { Phone } from 'lucide-react';
import api from '../services/api';
import SafetyPanel from '../components/SafetyPanel';

export default function SOSPage() {
  const [incidents, setIncidents] = useState([]);
  const [contacts, setContacts] = useState([]);
  const [message, setMessage] = useState('Need immediate assistance during my transit.');
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  const loadData = () => {
    Promise.all([api.get('/api/safety/sos/my'), api.get('/api/safety/contacts')])
      .then(([sRes, cRes]) => {
        setIncidents(sRes.data);
        setContacts(cRes.data);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleConfirmSOS = () => {
    setSubmitting(true);
    const submitWithCoords = (lat = null, lng = null) => {
      api
        .post('/api/safety/sos', { latitude: lat, longitude: lng, message })
        .then((res) => {
          setResult(res.data);
          loadData();
        })
        .finally(() => setSubmitting(false));
    };

    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => submitWithCoords(pos.coords.latitude, pos.coords.longitude),
        () => submitWithCoords(null, null),
        { timeout: 3000 }
      );
    } else {
      submitWithCoords(null, null);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <SafetyPanel
        contactsCount={contacts.length}
        message={message}
        onChangeMessage={setMessage}
        onConfirmSOS={handleConfirmSOS}
        submitting={submitting}
        lastResult={result}
      />

      <div className="grid gap-5 md:grid-cols-2">
        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-2 font-display text-sm font-bold text-[#18181B]">
            <Phone className="h-4 w-4 text-[#0F766E]" /> Designated Emergency Contacts
          </h2>
          <div className="mt-3 space-y-2 text-xs">
            {contacts.length === 0 && (
              <p className="text-slate-500">Add trusted contacts in your Profile page.</p>
            )}
            {contacts.map((c) => (
              <div key={c.id} className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] p-3">
                <p className="font-bold text-[#18181B]">
                  {c.contact_name} <span className="font-normal text-slate-500">({c.relationship})</span>
                </p>
                <p className="font-mono text-slate-600">{c.phone}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="font-display text-sm font-bold text-[#18181B]">Your SOS Incident Log</h2>
          <div className="mt-3 space-y-2 text-xs">
            {incidents.length === 0 && <p className="text-slate-500">No SOS incidents recorded.</p>}
            {incidents.map((inc) => (
              <div key={inc.id} className="rounded-xl border border-[#E6E4DD] p-3">
                <div className="flex justify-between">
                  <span className="font-mono font-bold text-[#18181B]">Incident #{inc.id}</span>
                  <span className="rounded bg-rose-100 px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-rose-800">
                    {inc.escalation_status}
                  </span>
                </div>
                <p className="mt-1 text-slate-600">{inc.message}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
