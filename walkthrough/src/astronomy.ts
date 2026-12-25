/**
 * High-precision astronomical Sun & Moon ephemeris for Northwest Mall, Houston, TX
 * (29.799097°N, 95.454010°W, America/Chicago CST/CDT), valid across 1968–2100.
 *
 * Implements Jean Meeus, *Astronomical Algorithms* (2nd ed.):
 *  - Solar coordinates (Ch. 25) with secular obliquity precession, nutation & refraction (< 0.01°)
 *  - Lunar coordinates (Ch. 47) with 18.6-yr nodal precession, apsidal precession & topocentric parallax (< 0.1°)
 *  - Exact lunar phase angle, illuminated fraction & waxing/waning state
 *  - Local Apparent Sidereal Time for accurate Houston starfield rotation
 */

export const NORTHWEST_MALL_LAT = 29.799097;
export const NORTHWEST_MALL_LON = -95.45401;
export const HOUSTON_TIMEZONE = 'America/Chicago';
export const MIN_DATE_ISO = '1968-01-01';
export const MAX_DATE_ISO = '2100-12-31';

export interface CelestialCoords {
  /** Altitude above the horizon in degrees (with atmospheric refraction). */
  altitudeDeg: number;
  /** Azimuth clockwise from True North in degrees [0, 360). 0=N, 90=E, 180=S, 270=W. */
  azimuthDeg: number;
  /** Right ascension in degrees [0, 360). */
  raDeg: number;
  /** Declination in degrees [-90, 90]. */
  decDeg: number;
  /** Unit vector in Three.js True-North world frame (+X East, +Y Up, -Z North). */
  dir: [number, number, number];
}

export interface MoonEphemeris extends CelestialCoords {
  /** Illuminated fraction in [0, 1]. */
  illumination: number;
  /** Synodic phase progress in [0, 1): 0=New, 0.25=First Quarter, 0.5=Full, 0.75=Last Quarter. */
  phaseFraction: number;
  /** Human-readable lunar phase label. */
  phaseName: string;
  /** Lunar phase icon. */
  phaseIcon: string;
  /** Geocentric Earth–Moon distance in km. */
  distanceKm: number;
}

export interface SkyEphemeris {
  dateIso: string;
  localHour: number;
  tzLabel: 'CST' | 'CDT';
  utcOffsetHours: number;
  julianDay: number;
  /** Local Apparent Sidereal Time in radians [0, 2π). */
  lstRad: number;
  sun: CelestialCoords;
  moon: MoonEphemeris;
}

const DEG2RAD = Math.PI / 180;
const RAD2DEG = 180 / Math.PI;
const AU_KM = 149597870.7;

function mod360(deg: number): number {
  const r = deg % 360;
  return r < 0 ? r + 360 : r;
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

export function clampDateIso(dateIso: string): string {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dateIso)) return '1968-10-24';
  if (dateIso < MIN_DATE_ISO) return MIN_DATE_ISO;
  if (dateIso > MAX_DATE_ISO) return MAX_DATE_ISO;
  return dateIso;
}

export function formatCompassBearing(azDeg: number): string {
  const dirs = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW'];
  return dirs[Math.round(mod360(azDeg) / 22.5) % 16];
}

/**
 * Determine America/Chicago UTC offset (hours, -6 CST or -5 CDT) at a given UTC timestamp.
 * Uses browser IANA tzdata when available, with historical US DST rules fallback.
 */
function getChicagoOffsetHours(utcMs: number): { offsetHours: number; tzLabel: 'CST' | 'CDT' } {
  try {
    const fmt = new Intl.DateTimeFormat('en-US', {
      timeZone: HOUSTON_TIMEZONE,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hourCycle: 'h23',
    });
    const parts = fmt.formatToParts(new Date(utcMs));
    const get = (type: string) => Number(parts.find((p) => p.type === type)?.value ?? 0);
    const asUtcMs = Date.UTC(get('year'), get('month') - 1, get('day'), get('hour'), get('minute'), get('second'));
    const diffHours = Math.round(((asUtcMs - utcMs) / 3600000) * 4) / 4;
    if (diffHours === -5 || diffHours === -6) {
      return { offsetHours: diffHours, tzLabel: diffHours === -5 ? 'CDT' : 'CST' };
    }
  } catch {
    // Fall through to rule-based US DST calculation
  }

  const d = new Date(utcMs - 6 * 3600000);
  const y = d.getUTCFullYear();
  const m = d.getUTCMonth() + 1;
  const day = d.getUTCDate();
  const nthSunday = (year: number, month: number, nth: number) => {
    const firstDow = new Date(Date.UTC(year, month - 1, 1)).getUTCDay();
    return 1 + ((7 - firstDow) % 7) + (nth - 1) * 7;
  };
  const lastSunday = (year: number, month: number) => {
    const daysInMonth = new Date(Date.UTC(year, month, 0)).getUTCDate();
    const lastDow = new Date(Date.UTC(year, month - 1, daysInMonth)).getUTCDay();
    return daysInMonth - lastDow;
  };

  let isDst = false;
  if (y >= 2007) {
    const startDay = nthSunday(y, 3, 2);
    const endDay = nthSunday(y, 11, 1);
    isDst = (m > 3 && m < 11) || (m === 3 && day >= startDay) || (m === 11 && day < endDay);
  } else if (y >= 1987) {
    const startDay = nthSunday(y, 4, 1);
    const endDay = lastSunday(y, 10);
    isDst = (m > 4 && m < 10) || (m === 4 && day >= startDay) || (m === 10 && day < endDay);
  } else {
    const startDay = lastSunday(y, 4);
    const endDay = lastSunday(y, 10);
    isDst = (m > 4 && m < 10) || (m === 4 && day >= startDay) || (m === 10 && day < endDay);
  }
  return { offsetHours: isDst ? -5 : -6, tzLabel: isDst ? 'CDT' : 'CST' };
}

/**
 * Convert Houston local date (YYYY-MM-DD) + fractional local hour [0..24) into UTC timestamp & zone info.
 */
function houstonLocalToUtc(
  dateIso: string,
  localHour: number,
): { utcMs: number; offsetHours: number; tzLabel: 'CST' | 'CDT' } {
  const [y, m, d] = dateIso.split('-').map(Number);
  const h = ((localHour % 24) + 24) % 24;
  const wholeH = Math.floor(h);
  const remMin = (h - wholeH) * 60;
  const wholeM = Math.floor(remMin);
  const wholeS = Math.round((remMin - wholeM) * 60);

  const wallAsUtc = Date.UTC(y, m - 1, d, wholeH, wholeM, wholeS);
  // Two-pass fixed-point resolution handles DST transition hours cleanly
  let guess = wallAsUtc + 6 * 3600000;
  let info = getChicagoOffsetHours(guess);
  guess = wallAsUtc - info.offsetHours * 3600000;
  info = getChicagoOffsetHours(guess);
  guess = wallAsUtc - info.offsetHours * 3600000;
  return { utcMs: guess, offsetHours: info.offsetHours, tzLabel: info.tzLabel };
}

/** Approximate Delta-T (TT - UT1) in seconds over 1968–2100 (Espenak & Meeus polynomial). */
function approxDeltaTSeconds(yearDec: number): number {
  if (yearDec < 1986) {
    const t = yearDec - 1975;
    return 45.45 + 1.067 * t - (t * t) / 260 - (t * t * t) / 718;
  }
  if (yearDec < 2005) {
    const t = yearDec - 2000;
    return 63.86 + 0.3345 * t - 0.060374 * t * t + 0.0017275 * t * t * t;
  }
  if (yearDec < 2050) {
    const t = yearDec - 2000;
    return 62.92 + 0.32217 * t + 0.005589 * t * t;
  }
  const t = (yearDec - 1820) / 100;
  return -20 + 32 * t * t - 0.5628 * (2150 - yearDec);
}

/** Saemundsson atmospheric refraction in degrees for true altitude in degrees. */
function atmosphericRefractionDeg(trueAltDeg: number): number {
  if (trueAltDeg < -2.0) return 0;
  const h = Math.max(trueAltDeg, -1.0);
  const rArcmin = 1.02 / Math.tan((h + 10.3 / (h + 5.11)) * DEG2RAD);
  return Math.max(0, rArcmin / 60);
}

function altAzToThreeDir(altDeg: number, azDeg: number): [number, number, number] {
  const alt = altDeg * DEG2RAD;
  const az = azDeg * DEG2RAD;
  const cosAlt = Math.cos(alt);
  // True-North Three.js frame: +X = East, +Y = Up, -Z = North
  return [Math.sin(az) * cosAlt, Math.sin(alt), -Math.cos(az) * cosAlt];
}

function equatorialToHorizontal(
  raDeg: number,
  decDeg: number,
  lstDeg: number,
  latDeg: number,
  applyRefraction: boolean,
): { altDeg: number; azDeg: number } {
  const H = mod360(lstDeg - raDeg) * DEG2RAD;
  const dec = decDeg * DEG2RAD;
  const lat = latDeg * DEG2RAD;

  const sinAlt = Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(H);
  const trueAltDeg = Math.asin(clamp(sinAlt, -1, 1)) * RAD2DEG;
  const altDeg = applyRefraction ? trueAltDeg + atmosphericRefractionDeg(trueAltDeg) : trueAltDeg;

  // Azimuth measured clockwise from True North (0=N, 90=E, 180=S, 270=W)
  const y = -Math.sin(H) * Math.cos(dec);
  const x = Math.sin(dec) * Math.cos(lat) - Math.cos(dec) * Math.sin(lat) * Math.cos(H);
  const azDeg = mod360(Math.atan2(y, x) * RAD2DEG);
  return { altDeg, azDeg };
}

// Meeus Ch. 47 Table 47.A: [D, M, M', F, coeff_l (10^-6 deg), coeff_r (0.001 km)]
const LUNAR_LR_TERMS: ReadonlyArray<readonly [number, number, number, number, number, number]> = [
  [0, 0, 1, 0, 6288774, -20905355],
  [2, 0, -1, 0, 1274027, -3699111],
  [2, 0, 0, 0, 658314, -2955968],
  [0, 0, 2, 0, 213618, -569925],
  [0, 1, 0, 0, -185116, 48888],
  [0, 0, 0, 2, -114332, -3149],
  [2, 0, -2, 0, 58793, 246158],
  [2, -1, -1, 0, 57066, -152138],
  [2, 0, 1, 0, 53322, -170733],
  [2, -1, 0, 0, 45758, -204586],
  [0, 1, -1, 0, -40923, -129620],
  [1, 0, 0, 0, -34720, 108743],
  [0, 1, 1, 0, -30383, 104755],
  [2, 0, 0, -2, 15327, 10321],
  [0, 0, 1, 2, -12528, 0],
  [0, 0, 1, -2, 10980, 79661],
  [4, 0, -1, 0, 10675, -34782],
  [0, 0, 3, 0, 10034, -23210],
  [4, 0, -2, 0, 8548, -21636],
  [2, 1, -1, 0, -7888, 24208],
  [2, 1, 0, 0, -6766, 30824],
  [1, 0, -1, 0, -5163, -8379],
  [1, 1, 0, 0, 4987, -16675],
  [2, -1, 1, 0, 4036, -12831],
  [2, 0, 2, 0, 3994, -10445],
  [4, 0, 0, 0, 3861, -11650],
  [2, 0, -3, 0, 3665, 14403],
  [0, 1, -2, 0, -2689, -7003],
  [2, 0, -1, 2, -2602, 0],
  [2, -1, -2, 0, 2390, 10056],
];

// Meeus Ch. 47 Table 47.B: [D, M, M', F, coeff_b (10^-6 deg)]
const LUNAR_B_TERMS: ReadonlyArray<readonly [number, number, number, number, number]> = [
  [0, 0, 0, 1, 5128122],
  [0, 0, 1, 1, 280602],
  [0, 0, 1, -1, 277693],
  [2, 0, 0, -1, 173237],
  [2, 0, -1, 1, 55413],
  [2, 0, -1, -1, 46271],
  [2, 0, 0, 1, 32573],
  [0, 0, 2, 1, 17198],
  [2, 0, 1, -1, 9266],
  [0, 0, 2, -1, 8822],
  [2, -1, 0, -1, 8216],
  [2, 0, -2, -1, 4324],
  [2, 0, 1, 1, 4200],
  [2, 1, 0, -1, -3359],
  [2, -1, -1, 1, 2463],
  [2, -1, 0, 1, 2211],
  [2, -1, -1, -1, 2065],
  [0, 1, -1, -1, -1870],
  [4, 0, -1, -1, 1828],
  [0, 1, 0, 1, -1794],
];

function classifyLunarPhase(phaseFraction: number): { name: string; icon: string } {
  const p = ((phaseFraction % 1) + 1) % 1;
  if (p < 0.03 || p >= 0.97) return { name: 'New Moon', icon: '🌑' };
  if (p < 0.22) return { name: 'Waxing Crescent', icon: '🌒' };
  if (p < 0.28) return { name: 'First Quarter', icon: '🌓' };
  if (p < 0.47) return { name: 'Waxing Gibbous', icon: '🌔' };
  if (p < 0.53) return { name: 'Full Moon', icon: '🌕' };
  if (p < 0.72) return { name: 'Waning Gibbous', icon: '🌖' };
  if (p < 0.78) return { name: 'Last Quarter', icon: '🌗' };
  return { name: 'Waning Crescent', icon: '🌘' };
}

/**
 * Compute full Sun + Moon ephemeris for Northwest Mall, Houston, TX on a given date and local hour.
 */
export function computeHoustonSkyEphemeris(
  dateIsoInput: string,
  localHour: number,
  latDeg = NORTHWEST_MALL_LAT,
  lonDeg = NORTHWEST_MALL_LON,
): SkyEphemeris {
  const dateIso = clampDateIso(dateIsoInput);
  const { utcMs, offsetHours, tzLabel } = houstonLocalToUtc(dateIso, localHour);

  const jdUt = utcMs / 86400000 + 2440587.5;
  const yearDec = 2000 + (jdUt - 2451545.0) / 365.25;
  const deltaT = approxDeltaTSeconds(yearDec);
  const jdTt = jdUt + deltaT / 86400;

  const T = (jdTt - 2451545.0) / 36525.0;
  const T2 = T * T;
  const T3 = T2 * T;
  const T4 = T3 * T;

  // Obliquity of the ecliptic & lunar ascending node (captures axial & nutation precession)
  const omegaDeg = mod360(125.04452 - 1934.136261 * T + 0.0020708 * T2 + T3 / 450000);
  const omegaRad = omegaDeg * DEG2RAD;
  const eps0Deg = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - 0.001813 * T))) / 60) / 60;
  const deltaPsiDeg = (-17.2 * Math.sin(omegaRad)) / 3600;
  const deltaEpsDeg = (9.2 * Math.cos(omegaRad)) / 3600;
  const epsDeg = eps0Deg + deltaEpsDeg;
  const epsRad = epsDeg * DEG2RAD;

  // Greenwich Mean & Apparent Sidereal Time (UT-based)
  const Tut = (jdUt - 2451545.0) / 36525.0;
  const gmstDeg = mod360(
    280.46061837 + 360.98564736629 * (jdUt - 2451545.0) + 0.000387933 * Tut * Tut - (Tut * Tut * Tut) / 38710000,
  );
  const gastDeg = mod360(gmstDeg + deltaPsiDeg * Math.cos(epsRad));
  const lstDeg = mod360(gastDeg + lonDeg);

  // ---------------- SUN (Meeus Ch. 25) ----------------
  const L0 = mod360(280.46646 + 36000.76983 * T + 0.0003032 * T2);
  const Msun = mod360(357.52911 + 35999.05029 * T - 0.0001537 * T2);
  const MsunRad = Msun * DEG2RAD;
  const Csun =
    (1.914602 - 0.004817 * T - 0.000014 * T2) * Math.sin(MsunRad) +
    (0.019993 - 0.000101 * T) * Math.sin(2 * MsunRad) +
    0.000289 * Math.sin(3 * MsunRad);
  const sunTrueLon = mod360(L0 + Csun);
  const sunAppLon = mod360(sunTrueLon - 0.00569 - 0.00478 * Math.sin(omegaRad));
  const sunEcc = 0.016708634 - 0.000042037 * T - 0.0000001267 * T2;
  const sunTrueAnomRad = (Msun + Csun) * DEG2RAD;
  const sunDistAu = (1.000001018 * (1 - sunEcc * sunEcc)) / (1 + sunEcc * Math.cos(sunTrueAnomRad));

  const sunLonRad = sunAppLon * DEG2RAD;
  const sunRaDeg = mod360(Math.atan2(Math.cos(epsRad) * Math.sin(sunLonRad), Math.cos(sunLonRad)) * RAD2DEG);
  const sunDecDeg = Math.asin(clamp(Math.sin(epsRad) * Math.sin(sunLonRad), -1, 1)) * RAD2DEG;
  const sunHoriz = equatorialToHorizontal(sunRaDeg, sunDecDeg, lstDeg, latDeg, true);

  // ---------------- MOON (Meeus Ch. 47) ----------------
  const Lp = mod360(218.3164477 + 481267.88123421 * T - 0.0015786 * T2 + T3 / 538841 - T4 / 65194000);
  const D = mod360(297.8501921 + 445267.1114034 * T - 0.0018819 * T2 + T3 / 545868 - T4 / 113065000);
  const M = mod360(357.5291092 + 35999.0502909 * T - 0.0001536 * T2 + T3 / 24490000);
  const Mp = mod360(134.9633964 + 477198.8675055 * T + 0.0087414 * T2 + T3 / 69699 - T4 / 14712000);
  const F = mod360(93.272095 + 483202.0175233 * T - 0.0036539 * T2 - T3 / 3526000 + T4 / 863310000);

  const A1 = mod360(119.75 + 131.849 * T) * DEG2RAD;
  const A2 = mod360(53.09 + 479264.29 * T) * DEG2RAD;
  const A3 = mod360(313.45 + 481266.484 * T) * DEG2RAD;

  const E = 1 - 0.002516 * T - 0.0000074 * T2;
  const E2 = E * E;

  let sumL = 0;
  let sumR = 0;
  for (const [dC, mC, mpC, fC, lCoeff, rCoeff] of LUNAR_LR_TERMS) {
    const arg = (dC * D + mC * M + mpC * Mp + fC * F) * DEG2RAD;
    const eMult = Math.abs(mC) === 1 ? E : Math.abs(mC) === 2 ? E2 : 1;
    sumL += lCoeff * eMult * Math.sin(arg);
    if (rCoeff !== 0) {
      sumR += rCoeff * eMult * Math.cos(arg);
    }
  }
  // Additive Venus, Jupiter & Earth-flattening longitude terms
  sumL += 3958 * Math.sin(A1) + 1962 * Math.sin((Lp - F) * DEG2RAD) + 318 * Math.sin(A2);

  let sumB = 0;
  for (const [dC, mC, mpC, fC, bCoeff] of LUNAR_B_TERMS) {
    const arg = (dC * D + mC * M + mpC * Mp + fC * F) * DEG2RAD;
    const eMult = Math.abs(mC) === 1 ? E : Math.abs(mC) === 2 ? E2 : 1;
    sumB += bCoeff * eMult * Math.sin(arg);
  }
  sumB +=
    -2235 * Math.sin(Lp * DEG2RAD) +
    382 * Math.sin(A3) +
    175 * Math.sin(A1 - F * DEG2RAD) +
    175 * Math.sin(A1 + F * DEG2RAD) +
    127 * Math.sin((Lp - Mp) * DEG2RAD) -
    115 * Math.sin((Lp + Mp) * DEG2RAD);

  const moonLonDeg = mod360(Lp + sumL * 1e-6 + deltaPsiDeg);
  const moonLatDeg = sumB * 1e-6;
  const moonDistKm = 385000.56 + sumR * 0.001;

  const mlon = moonLonDeg * DEG2RAD;
  const mlat = moonLatDeg * DEG2RAD;
  const moonRaDeg = mod360(
    Math.atan2(Math.sin(mlon) * Math.cos(epsRad) - Math.tan(mlat) * Math.sin(epsRad), Math.cos(mlon)) * RAD2DEG,
  );
  const moonDecDeg =
    Math.asin(clamp(Math.sin(mlat) * Math.cos(epsRad) + Math.cos(mlat) * Math.sin(epsRad) * Math.sin(mlon), -1, 1)) *
    RAD2DEG;

  // Geocentric -> Topocentric horizontal parallax correction (up to ~1 deg at horizon)
  const geoHoriz = equatorialToHorizontal(moonRaDeg, moonDecDeg, lstDeg, latDeg, false);
  const horizParallaxDeg = Math.asin(clamp(6378.14 / moonDistKm, 0, 1)) * RAD2DEG;
  const topoTrueAlt = geoHoriz.altDeg - horizParallaxDeg * Math.cos(geoHoriz.altDeg * DEG2RAD);
  const moonAltDeg = topoTrueAlt + atmosphericRefractionDeg(topoTrueAlt);
  const moonAzDeg = geoHoriz.azDeg;

  // Exact lunar phase angle & illuminated fraction (Meeus Ch. 48)
  const sDec = sunDecDeg * DEG2RAD;
  const mDec = moonDecDeg * DEG2RAD;
  const cosPsi = clamp(
    Math.sin(sDec) * Math.sin(mDec) + Math.cos(sDec) * Math.cos(mDec) * Math.cos((sunRaDeg - moonRaDeg) * DEG2RAD),
    -1,
    1,
  );
  const psi = Math.acos(cosPsi);
  const sunDistKm = sunDistAu * AU_KM;
  const phaseAngle = Math.atan2(sunDistKm * Math.sin(psi), moonDistKm - sunDistKm * cosPsi);
  const illumination = clamp((1 + Math.cos(phaseAngle)) * 0.5, 0, 1);
  const phaseFraction = mod360(moonLonDeg - sunAppLon) / 360;
  const phaseInfo = classifyLunarPhase(phaseFraction);

  return {
    dateIso,
    localHour: ((localHour % 24) + 24) % 24,
    tzLabel,
    utcOffsetHours: offsetHours,
    julianDay: jdUt,
    lstRad: lstDeg * DEG2RAD,
    sun: {
      altitudeDeg: sunHoriz.altDeg,
      azimuthDeg: sunHoriz.azDeg,
      raDeg: sunRaDeg,
      decDeg: sunDecDeg,
      dir: altAzToThreeDir(sunHoriz.altDeg, sunHoriz.azDeg),
    },
    moon: {
      altitudeDeg: moonAltDeg,
      azimuthDeg: moonAzDeg,
      raDeg: moonRaDeg,
      decDeg: moonDecDeg,
      dir: altAzToThreeDir(moonAltDeg, moonAzDeg),
      illumination,
      phaseFraction,
      phaseName: phaseInfo.name,
      phaseIcon: phaseInfo.icon,
      distanceKm: moonDistKm,
    },
  };
}
