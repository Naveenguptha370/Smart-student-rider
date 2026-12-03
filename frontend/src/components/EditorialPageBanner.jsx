import React from 'react';

export default function EditorialPageBanner({
  eyebrow = 'CAMPUSMOVE AI',
  title,
  subtitle,
  badge = null,
  actions = null,
}) {
  return (
    <div className="animate-fade-up relative overflow-hidden rounded-3xl border border-white/15 bg-slate-950 px-5 py-6 text-white shadow-panel sm:px-8 sm:py-7">
      {/* Atmospheric Campus Photography Strip */}
      <img
        src="/hero-campus.jpg"
        alt=""
        aria-hidden="true"
        className="animate-kenburns absolute inset-0 h-full w-full object-cover object-center opacity-50"
      />
      <div className="absolute inset-0 bg-gradient-to-r from-[#0B1312]/90 via-[#0F1B19]/75 to-[#0B1312]/80" />

      <div className="relative z-10 flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.24em] text-emerald-300">
              {eyebrow}
            </span>
            {badge}
          </div>
          <h1 className="mt-1.5 font-serif text-2xl font-semibold tracking-wide text-white sm:text-4xl">
            {title}
          </h1>
          {subtitle && (
            <p className="mt-1.5 max-w-2xl text-xs leading-relaxed text-white/75 sm:text-sm">
              {subtitle}
            </p>
          )}
        </div>

        {actions && <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div>}
      </div>
    </div>
  );
}
