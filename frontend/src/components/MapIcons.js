import L from 'leaflet';

function createPin(bg, ring, svg, label = '', pulse = false) {
  return L.divIcon({
    className: 'custom-div-icon',
    html: `
      <div style="display:flex;flex-direction:column;align-items:center;transform:translate(-50%,-50%);">
        <div style="position:relative;width:34px;height:34px;border-radius:12px;background:${bg};border:2px solid ${ring};box-shadow:0 4px 12px rgba(24,24,27,0.22);display:flex;align-items:center;justify-content:center;color:#fff;">
          ${pulse ? `<span style="position:absolute;inset:-4px;border-radius:14px;border:2px solid ${bg};opacity:0.45;"></span>` : ''}
          ${svg}
        </div>
        ${label ? `<span style="margin-top:3px;padding:1px 6px;border-radius:6px;background:rgba(24,24,27,0.88);color:#fff;font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:600;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,0.18);">${label}</span>` : ''}
      </div>
    `,
    iconSize: [34, 34],
    iconAnchor: [17, 17],
  });
}

export const BusMarkerIcon = (label = 'BUS', selected = false) =>
  createPin(
    selected ? '#0F766E' : '#1E293B',
    '#FFFFFF',
    `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M8 6v6"/><path d="M15 6v6"/><path d="M2 12h19.6"/><path d="M18 18h3s.5-1.7.8-2.8c.1-.4.2-.8.2-1.2 0-.4-.1-.8-.2-1.2l-1.4-5C20.1 6.8 19.1 6 18 6H4a2 2 0 0 0-2 2v10h3"/><circle cx="7" cy="18" r="2"/><path d="M9 18h5"/><circle cx="16" cy="18" r="2"/></svg>`,
    label,
    selected
  );

export const BikeRiderIcon = (label = 'BIKE') =>
  createPin(
    '#059669',
    '#FFFFFF',
    `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="18.5" cy="17.5" r="3.5"/><circle cx="5.5" cy="17.5" r="3.5"/><circle cx="15" cy="5" r="1"/><path d="M12 17.5V14l-3-3 4-3 2 3h2"/></svg>`,
    label
  );

export const CarRiderIcon = (label = 'CAR') =>
  createPin(
    '#0F766E',
    '#FFFFFF',
    `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><path d="M9 17h6"/><circle cx="17" cy="17" r="2"/></svg>`,
    label
  );

export const BusStopMarkerIcon = (isActive = false, isTerminal = false) =>
  L.divIcon({
    className: 'custom-div-icon',
    html: `<div style="width:${isActive || isTerminal ? 16 : 12}px;height:${isActive || isTerminal ? 16 : 12}px;border-radius:9999px;background:${isActive ? '#0D9488' : isTerminal ? '#18181B' : '#FFFFFF'};border:3px solid ${isActive ? '#FFFFFF' : '#0F766E'};box-shadow:0 2px 6px rgba(24,24,27,0.28);transform:translate(-50%,-50%);"></div>`,
    iconSize: [16, 16],
    iconAnchor: [8, 8],
  });

export const OriginMarkerIcon = createPin(
  '#0D9488',
  '#FFFFFF',
  `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="4"/><path d="M12 2v4"/><path d="M12 18v4"/><path d="M2 12h4"/><path d="M18 12h4"/></svg>`,
  'ORIGIN'
);

export const DestinationMarkerIcon = createPin(
  '#B91C1C',
  '#FFFFFF',
  `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" x2="4" y1="22" y2="15"/></svg>`,
  'DEST'
);

export const UserLocationMarkerIcon = L.divIcon({
  className: 'custom-div-icon',
  html: `<div style="width:16px;height:16px;border-radius:9999px;background:#0D9488;border:3px solid #FFFFFF;box-shadow:0 0 0 6px rgba(13,148,136,0.24);transform:translate(-50%,-50%);"></div>`,
  iconSize: [16, 16],
  iconAnchor: [8, 8],
});

// Backwards-compatible aliases if imported directly
export const busIcon = BusMarkerIcon;
export const bikeIcon = BikeRiderIcon;
export const carIcon = CarRiderIcon;
export const busStopIcon = BusStopMarkerIcon(false, false);
export const pickupIcon = OriginMarkerIcon;
export const dropIcon = DestinationMarkerIcon;
export const userLocationIcon = UserLocationMarkerIcon;
