import React from 'react';
import { Bell, CheckCheck } from 'lucide-react';
import { EmptyState } from './StateViews';

export default function NotificationCenter({ items = [], onMarkRead, onMarkAllRead }) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="flex items-center gap-2 font-display text-2xl font-extrabold text-[#18181B]">
          <Bell className="h-5 w-5 text-[#0F766E]" /> Notifications
        </h1>
        {items.some((n) => !n.is_read) && onMarkAllRead && (
          <button
            type="button"
            onClick={onMarkAllRead}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#E6E4DD] bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-[#F8F7F4]"
          >
            <CheckCheck className="h-3.5 w-3.5 text-[#0F766E]" /> Mark All Read
          </button>
        )}
      </div>

      {items.length === 0 ? (
        <EmptyState
          icon={Bell}
          title="All caught up"
          description="Ride updates, OTP alerts, verification notices, and verified disruption warnings appear here."
        />
      ) : (
        <div className="space-y-2.5">
          {items.map((n) => (
            <div
              key={n.id}
              className={`flex items-start justify-between gap-4 rounded-2xl border p-4 transition ${
                n.is_read
                  ? 'border-[#E6E4DD] bg-white'
                  : 'border-[#0D9488]/50 bg-teal-50/40 shadow-soft'
              }`}
            >
              <div>
                <span className="rounded-md bg-[#F1EFEA] px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-slate-600">
                  {n.category}
                </span>
                <h3 className="mt-1.5 text-sm font-bold text-[#18181B]">{n.title}</h3>
                <p className="mt-0.5 text-xs leading-relaxed text-slate-600">{n.message}</p>
              </div>
              {!n.is_read && onMarkRead && (
                <button
                  type="button"
                  onClick={() => onMarkRead(n.id)}
                  className="shrink-0 rounded-xl bg-[#0F766E] px-3 py-1.5 text-[11px] font-bold text-white hover:bg-[#115E59]"
                >
                  Mark Read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
