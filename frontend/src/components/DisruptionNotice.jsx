import React from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, ArrowRight, Clock } from 'lucide-react';

export default function DisruptionNotice({ disruptions = [], compact = false }) {
  if (!disruptions || disruptions.length === 0) return null;
  const primary = disruptions[0];

  return (
    <div className="rounded-2xl border border-amber-200 bg-amber-50/80 p-4 shadow-soft">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-amber-100 text-amber-800">
            <AlertTriangle className="h-4 w-4" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-bold text-amber-950">
                Smart Community Ride Mode Active
              </span>
              <span className="rounded-md bg-amber-200/80 px-2 py-0.5 font-mono text-[10px] font-bold text-amber-950">
                {primary.source_label}
              </span>
              {primary.updated_at && (
                <span className="inline-flex items-center gap-1 text-[11px] text-amber-800">
                  <Clock className="h-3 w-3" /> {new Date(primary.updated_at).toLocaleTimeString()}
                </span>
              )}
            </div>
            <p className="mt-1 text-xs font-medium text-amber-900">{primary.title}</p>
            {!compact && (
              <p className="mt-0.5 text-[11px] text-amber-800/90">
                Affected Corridor: <b>{primary.affected_area}</b> — Community rider search radius expanded.
              </p>
            )}
          </div>
        </div>

        <Link
          to="/rides/search?disruption=1"
          className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-amber-800 px-4 py-2 text-xs font-bold text-white transition hover:bg-amber-900"
        >
          View Alternatives <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </div>
  );
}
