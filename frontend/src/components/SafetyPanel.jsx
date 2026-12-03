import React, { useState } from 'react';
import { AlertOctagon, CheckCircle2, ShieldAlert } from 'lucide-react';

export default function SafetyPanel({
  contactsCount = 0,
  message,
  onChangeMessage,
  onConfirmSOS,
  submitting = false,
  lastResult = null,
}) {
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [confirmChecked, setConfirmChecked] = useState(false);

  const handleConfirm = () => {
    if (!confirmChecked) return;
    setConfirmOpen(false);
    setConfirmChecked(false);
    onConfirmSOS();
  };

  return (
    <div className="rounded-2xl border border-rose-200 bg-white p-6 shadow-soft">
      <div className="flex items-start gap-3.5">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-rose-100 text-rose-700">
          <ShieldAlert className="h-6 w-6" />
        </div>
        <div>
          <h1 className="font-display text-xl font-extrabold text-[#18181B]">
            Emergency SOS &amp; Safety Escalation
          </h1>
          <p className="mt-1 text-xs leading-relaxed text-slate-600">
            Logs an emergency incident, attaches your GPS coordinates (if consented), and notifies platform administrators and your{' '}
            <b>{contactsCount}</b> designated emergency contact(s).
          </p>
          <p className="mt-1.5 rounded-lg bg-rose-50 px-3 py-1.5 text-[11px] font-semibold text-rose-800">
            Important: This prototype does not automatically dial or dispatch police/112 services. Call 112 directly in a real emergency.
          </p>
        </div>
      </div>

      <div className="mt-5 space-y-3">
        <label className="block text-xs font-semibold text-slate-700">Emergency Details</label>
        <textarea
          rows={2}
          value={message}
          onChange={(e) => onChangeMessage(e.target.value)}
          className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3.5 py-2.5 text-sm focus:border-rose-400 focus:bg-white focus:outline-none"
        />

        {!confirmOpen ? (
          <button
            type="button"
            onClick={() => setConfirmOpen(true)}
            disabled={submitting}
            className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-5 py-3 text-sm font-bold text-white shadow-soft transition hover:bg-rose-700 disabled:opacity-60"
          >
            <AlertOctagon className="h-4 w-4" />
            Prepare Emergency SOS Alert
          </button>
        ) : (
          <div className="rounded-2xl border border-rose-300 bg-rose-50 p-4 space-y-3">
            <p className="text-xs font-bold text-rose-950">
              Confirm SOS Escalation (Prevents Accidental Activation)
            </p>
            <label className="flex items-start gap-2 text-xs text-rose-900">
              <input
                type="checkbox"
                checked={confirmChecked}
                onChange={(e) => setConfirmChecked(e.target.checked)}
                className="mt-0.5 rounded border-rose-400 text-rose-600"
              />
              <span>
                I confirm this is an intentional safety escalation and want to alert my emergency contacts and platform administrators.
              </span>
            </label>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={handleConfirm}
                disabled={!confirmChecked || submitting}
                className="rounded-xl bg-rose-700 px-4 py-2 text-xs font-bold text-white hover:bg-rose-800 disabled:opacity-40"
              >
                {submitting ? 'Sending Alert...' : 'Confirm & Send SOS Now'}
              </button>
              <button
                type="button"
                onClick={() => {
                  setConfirmOpen(false);
                  setConfirmChecked(false);
                }}
                className="rounded-xl border border-rose-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>

      {lastResult && (
        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-950">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
          <div>
            <p className="font-bold">SOS Incident #{lastResult.id} Logged</p>
            <p className="mt-0.5">{lastResult.disclaimer}</p>
          </div>
        </div>
      )}
    </div>
  );
}
