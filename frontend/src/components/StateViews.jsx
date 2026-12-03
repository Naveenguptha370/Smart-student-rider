import React from 'react';
import { AlertCircle, Inbox, RefreshCw } from 'lucide-react';

export function LoadingState({ rows = 3, label = 'Loading mobility data...' }) {
  return (
    <div className="space-y-3" aria-busy="true" aria-label={label}>
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="animate-pulse rounded-2xl border border-[#E6E4DD] bg-white p-4 shadow-soft"
        >
          <div className="flex items-center justify-between gap-4">
            <div className="h-4 w-1/3 rounded-md bg-[#ECEAE4]" />
            <div className="h-5 w-16 rounded-full bg-[#ECEAE4]" />
          </div>
          <div className="mt-3 h-3 w-2/3 rounded-md bg-[#F1EFEA]" />
          <div className="mt-2 h-3 w-1/2 rounded-md bg-[#F1EFEA]" />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({
  icon: Icon = Inbox,
  title = 'No results found',
  description = 'Try adjusting your search points, time window, or filters.',
  action = null,
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#D6D3C9] bg-white/80 px-6 py-10 text-center">
      <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#F1EFEA] text-slate-600">
        <Icon className="h-5 w-5" />
      </div>
      <h3 className="mt-3 text-sm font-bold text-[#18181B]">{title}</h3>
      <p className="mt-1 max-w-sm text-xs leading-relaxed text-slate-500">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({
  message = 'Unable to load data right now.',
  onRetry = null,
}) {
  return (
    <div className="flex items-start justify-between gap-3 rounded-2xl border border-rose-200 bg-rose-50/90 px-4 py-3 text-sm text-rose-900">
      <div className="flex items-start gap-2.5">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
        <span className="text-xs font-medium leading-relaxed">{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-xs font-semibold text-rose-700 border border-rose-200 hover:bg-rose-50"
        >
          <RefreshCw className="h-3 w-3" /> Retry
        </button>
      )}
    </div>
  );
}
