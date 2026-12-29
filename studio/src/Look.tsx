// S3 (13.12.2026): gemeinsame Look-Bausteine fuer die sechs Look-Kompositionen (Try AI: Papier, Neon, Bloecke;
// Echoes: Akte, Karte, Zaehler). Cover = Frame 0 mit vollstaendigem Hook in der sicheren Zone, Wort-Captions je Look,
// Keyword-CTA als Schlussbild. Sichere Zone (TikTok-Bedienelemente): x 60-940, y 220-1480; rechts unten liegen die Icons.
import React from 'react';
import {AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useVideoConfig} from 'remotion';
import {wortgruppe} from './woerter';

export type Pal = {bg: string; bg2: string; ink: string; mute: string; karte: string; rand: string; a1: string; a2: string; ok: string; bad: string; dunkel: boolean; glow: string};
export type LookDef = {id: string; kanal: 'try' | 'echoes'; pal: Pal; kopf: string; text: string; akzent: string; kopfR: number};
export type CoverProps = {layout: string; s?: number; e: number; hook: string; bild?: string | null; jahr?: number | null; ort?: string};
export type KwCta = {s: number; wort: string; label: string} | null;
type Wort = {s: number; e: number; t: string; hl?: boolean};

const SANS = '"Inter", system-ui, sans-serif', ARCH = '"Archivo Black", "Inter", sans-serif', MONO = '"JetBrains Mono", monospace';
const SERIF = '"Playfair Display", Georgia, serif', ANTON = 'Anton, Impact, sans-serif', MASCH = '"Courier Prime", "Courier New", monospace';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const outE = Easing.out(Easing.cubic);

export const LOOKS: Record<string, LookDef> = {
  papier: {id: 'papier', kanal: 'try', kopf: SERIF, text: SANS, akzent: SERIF, kopfR: 0.6,
    pal: {bg: '#F3EBDD', bg2: '#E9DDC7', ink: '#23201B', mute: '#7A6E5F', karte: '#FFFBF3', rand: 'rgba(35,32,27,0.16)', a1: '#C8553D', a2: '#F2C14E', ok: '#2E7D52', bad: '#B23A48', dunkel: false, glow: 'rgba(200,85,61,0.16)'}},
  neon: {id: 'neon', kanal: 'try', kopf: MONO, text: SANS, akzent: MONO, kopfR: 0.62,
    pal: {bg: '#04060A', bg2: '#08110C', ink: '#E8FFF2', mute: '#6B8F7E', karte: 'rgba(8,26,17,0.78)', rand: 'rgba(57,255,136,0.38)', a1: '#39FF88', a2: '#00E5FF', ok: '#39FF88', bad: '#FF3B6B', dunkel: true, glow: 'rgba(57,255,136,0.22)'}},
  bloecke: {id: 'bloecke', kanal: 'try', kopf: ARCH, text: SANS, akzent: ARCH, kopfR: 0.74,
    pal: {bg: '#EFE6D6', bg2: '#E4D8C2', ink: '#1E1B16', mute: '#776B5B', karte: '#FFFFFF', rand: 'rgba(30,27,22,0.14)', a1: '#E0412F', a2: '#F5B83D', ok: '#2F9E5B', bad: '#E0412F', dunkel: false, glow: 'rgba(224,65,47,0.16)'}},
  akte: {id: 'akte', kanal: 'echoes', kopf: MASCH, text: MASCH, akzent: SERIF, kopfR: 0.6,
    pal: {bg: '#E2CFA3', bg2: '#D6C08E', ink: '#2A1F12', mute: '#6E5A3C', karte: '#F4E9CF', rand: 'rgba(42,31,18,0.25)', a1: '#A3271F', a2: '#C9A227', ok: '#2E6B3F', bad: '#A3271F', dunkel: false, glow: 'rgba(163,39,31,0.15)'}},
  karte: {id: 'karte', kanal: 'echoes', kopf: SERIF, text: SERIF, akzent: SERIF, kopfR: 0.56,
    pal: {bg: '#EADBB8', bg2: '#DCC79A', ink: '#1F2A36', mute: '#5C6670', karte: '#F3E8CC', rand: 'rgba(31,42,54,0.25)', a1: '#B5442E', a2: '#2F5D8A', ok: '#2E6B3F', bad: '#B5442E', dunkel: false, glow: 'rgba(47,93,138,0.16)'}},
  zaehler: {id: 'zaehler', kanal: 'echoes', kopf: ANTON, text: SANS, akzent: MONO, kopfR: 0.46,
    pal: {bg: '#0E1114', bg2: '#161B20', ink: '#F2E9D8', mute: '#8A8F96', karte: '#1A2027', rand: 'rgba(255,176,0,0.30)', a1: '#FFB000', a2: '#E5484D', ok: '#3DD68C', bad: '#E5484D', dunkel: true, glow: 'rgba(255,176,0,0.18)'}},
};

export const LookFonts: React.FC = () => (
  <style>{`
    @font-face{font-family:"Inter";src:url(${staticFile('fonts/inter-latin-wght-normal.woff2')}) format("woff2");font-weight:100 900}
    @font-face{font-family:"Inter";src:url(${staticFile('fonts/inter-latin-ext-wght-normal.woff2')}) format("woff2");font-weight:100 900;unicode-range:U+0100-024F}
    @font-face{font-family:"Archivo Black";src:url(${staticFile('fonts/ArchivoBlack-Regular.ttf')})}
    @font-face{font-family:"JetBrains Mono";src:url(${staticFile('fonts/JetBrainsMono-VF.ttf')});font-weight:100 800}
    @font-face{font-family:Anton;src:url(${staticFile('fonts/Anton-Regular.ttf')})}
    @font-face{font-family:"Playfair Display";src:url(${staticFile('fonts/PlayfairDisplay-VF.ttf')});font-weight:400 900}
    @font-face{font-family:"Playfair Display";font-style:italic;src:url(${staticFile('fonts/PlayfairDisplay-Italic-VF.ttf')});font-weight:400 900}
    @font-face{font-family:"Courier Prime";src:url(${staticFile('fonts/CourierPrime-Bold.ttf')});font-weight:700}
  `}</style>
);

// Schriftgroesse so waehlen, dass kein Wort umbricht (Video-QC 13.12.: zerfallende Grossschrift) und hoechstens maxZeilen entstehen.
// Review 13.12.: Passt ein Kompositum selbst bei min nicht, nicht weiter schrumpfen, sondern weich trennen (setzen()).
const zeilenBei = (ws: string[], proZeile: number, teilen: boolean) => {
  let z = 1, len = 0;
  for (const w0 of ws) {
    const stuecke = teilen && w0.length > proZeile ? Math.ceil(w0.length / Math.max(1, proZeile - 1)) : 1;
    const w = stuecke > 1 ? w0.slice(-((w0.length % (proZeile - 1)) || (proZeile - 1))) : w0;
    if (stuecke > 1) {z += (len ? 1 : 0) + stuecke - 1; len = w.length; continue;}
    if (len && len + 1 + w.length > proZeile) {z++; len = w.length;} else len += (len ? 1 : 0) + w.length;
  }
  return z;
};
export const passend = (text: string, breite: number, max: number, min: number, r: number, maxZeilen: number) => {
  const ws = (text || '').split(/\s+/).filter(Boolean);
  for (let g = max; g >= min; g -= 2) {   // 1. ohne Trennung
    const proZeile = Math.floor(breite / (g * r));
    if (ws.some((w) => w.length > proZeile)) continue;
    if (zeilenBei(ws, proZeile, false) <= maxZeilen) return g;
  }
  for (let g = max; g >= min; g -= 2) {   // 2. mit weicher Trennung ueberlanger Woerter
    if (zeilenBei(ws, Math.floor(breite / (g * r)), true) <= maxZeilen + 1) return g;
  }
  return min;
};
// gleich lange Teile (kein Rest wie 'rn'), Trennstelle bevorzugt nach Fugen-s/-ung/-en in der Naehe
const trenne = (w: string, n: number) => {
  const k = Math.ceil(w.length / n), soll = Math.ceil(w.length / k), t: string[] = [];
  let rest = w;
  while (rest.length > n) {
    let cut = soll;
    for (const d of [0, 1, -1, 2, -2, 3, -3]) {
      const c = soll + d;
      if (c >= 3 && c <= n && c <= rest.length - 3 && /(keits|heits|ungs|schafts|schutz|tions|s|ung|en|er|ts)$/i.test(rest.slice(0, c))) {cut = c; break;}
    }
    t.push(rest.slice(0, cut)); rest = rest.slice(cut);
  }
  t.push(rest);
  return t.join('\u00AD');
};
// -> [Schriftgroesse, Text mit weichen Trennstellen in Woertern, die bei dieser Groesse nicht in eine Zeile passen]
export const setzen = (text: string, breite: number, max: number, min: number, r: number, maxZeilen: number): [number, string] => {
  const g = passend(text, breite, max, min, r, maxZeilen);
  const proZeile = Math.max(4, Math.floor(breite / (g * r)));
  return [g, (text || '').split(/(\s+)/).map((w) => (w.length > proZeile ? trenne(w, proZeile - 1) : w)).join('')];
};
const kein = {wordBreak: 'keep-all', overflowWrap: 'normal', hyphens: 'manual'} as const;

const rnd = (i: number) => {const x = Math.sin(i * 12.9898) * 43758.5453; return x - Math.floor(x);};

// ---------------------------------------------------------------- Hintergruende (unter den Szenen)
export const LookGrund: React.FC<{L: LookDef; t: number}> = ({L, t}) => {
  const P = L.pal;
  if (L.id === 'neon') return (
    <AbsoluteFill style={{background: P.bg}}>
      <AbsoluteFill style={{backgroundImage: `linear-gradient(${P.rand} 1px, transparent 1px), linear-gradient(90deg, ${P.rand} 1px, transparent 1px)`,
        backgroundSize: '72px 72px', opacity: 0.22, transform: `translateY(${(t * 18) % 72}px)`}} />
      <AbsoluteFill style={{background: `radial-gradient(circle at 50% ${40 + Math.sin(t * 0.4) * 6}%, ${P.glow}, transparent 60%)`}} />
    </AbsoluteFill>
  );
  if (L.id === 'bloecke') return (
    <AbsoluteFill style={{background: `linear-gradient(180deg, ${P.bg}, ${P.bg2})`}}>
      <AbsoluteFill style={{backgroundImage: `linear-gradient(30deg, rgba(0,0,0,0.035) 12%, transparent 12.5%, transparent 87%, rgba(0,0,0,0.035) 87.5%)`, backgroundSize: '80px 140px'}} />
    </AbsoluteFill>
  );
  if (L.id === 'papier') return (
    <AbsoluteFill style={{background: P.bg}}>
      <AbsoluteFill style={{backgroundImage: 'repeating-linear-gradient(0deg, rgba(35,32,27,0.05) 0 2px, transparent 2px 58px)', backgroundPosition: '0 30px'}} />
      <AbsoluteFill style={{background: `radial-gradient(circle at ${30 + Math.sin(t * 0.3) * 10}% 20%, rgba(255,255,255,0.55), transparent 55%)`}} />
      <AbsoluteFill style={{boxShadow: 'inset 0 0 160px rgba(120,90,50,0.22)'}} />
    </AbsoluteFill>
  );
  if (L.id === 'akte') return (
    <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 35%, ${P.karte} 0%, ${P.bg} 55%, ${P.bg2} 100%)`}}>
      <AbsoluteFill style={{opacity: 0.18, backgroundImage: `radial-gradient(${P.mute} 0.8px, transparent 0.8px)`, backgroundSize: '6px 6px'}} />
    </AbsoluteFill>
  );
  if (L.id === 'karte') return (
    <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 40%, ${P.karte} 0%, ${P.bg} 60%, ${P.bg2} 100%)`}}>
      <AbsoluteFill style={{backgroundImage: `linear-gradient(${P.rand} 1.5px, transparent 1.5px), linear-gradient(90deg, ${P.rand} 1.5px, transparent 1.5px)`, backgroundSize: '180px 180px', opacity: 0.55}} />
    </AbsoluteFill>
  );
  return (   // zaehler
    <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 30%, ${P.bg2} 0%, ${P.bg} 70%)`}}>
      <AbsoluteFill style={{backgroundImage: `repeating-linear-gradient(90deg, rgba(255,176,0,0.05) 0 2px, transparent 2px 120px)`}} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- Signatur-Elemente (ueber den Szenen, in der sicheren Zone)
const PixelMaskottchen: React.FC<{t: number; spricht: boolean; P: Pal; freut: boolean}> = ({t, spricht, P, freut}) => {
  // 12x12-Pixelfigur (eigene Gestaltung): Kopf mit Antenne, Augen blinzeln, Mund oeffnet beim Sprechen
  const blinz = (t % 3.1) < 0.12;
  const mund = spricht ? Math.abs(Math.sin(t * 16)) > 0.4 : false;
  const px: [number, number, string][] = [];
  const set = (x: number, y: number, c: string) => px.push([x, y, c]);
  for (let x = 2; x <= 9; x++) for (let y = 3; y <= 9; y++) set(x, y, P.a1);
  set(5, 1, P.ink); set(6, 1, P.ink); set(5, 2, P.ink); set(6, 2, P.ink); set(6, 0, P.a2);
  for (let x = 3; x <= 8; x++) set(x, 4, '#FFF8EC');
  for (let x = 3; x <= 8; x++) set(x, 5, '#FFF8EC');
  if (!blinz) {set(4, 4, P.ink); set(4, 5, P.ink); set(7, 4, P.ink); set(7, 5, P.ink);} else {set(4, 5, P.ink); set(7, 5, P.ink);}
  set(4, 7, P.ink); set(5, 7, P.ink); set(6, 7, P.ink); set(7, 7, P.ink);
  if (mund || freut) {set(5, 8, P.ink); set(6, 8, P.ink);}
  set(1, 6, P.a1); set(10, 6, P.a1); set(1, 7 - (freut ? 2 : 0), P.a1); set(10, 7 - (freut ? 2 : 0), P.a1);
  set(3, 10, P.ink); set(4, 10, P.ink); set(7, 10, P.ink); set(8, 10, P.ink);
  const s = 10, hupf = freut ? Math.abs(Math.sin(t * 9)) * 14 : Math.sin(t * 2.4) * 4;
  return (
    <svg width={s * 12} height={s * 12} style={{position: 'absolute', left: 70, top: 1372 - hupf}} viewBox="0 0 12 12" shapeRendering="crispEdges">
      {px.map(([x, y, c], i) => <rect key={i} x={x} y={y} width={1} height={1} fill={c} />)}
    </svg>
  );
};

export const LookDeko: React.FC<{L: LookDef; t: number; dauer: number; spricht: boolean; szenen: {s: number}[]; ctaAn: boolean; idx: number; fall?: string; ort?: string; lat?: number | null; lon?: number | null; titelAn?: boolean}> =
  ({L, t, dauer, spricht, szenen, ctaAn, idx, fall, ort, lat, lon, titelAn}) => {
  const P = L.pal;
  const fps = useVideoConfig().fps;
  if (L.id === 'papier') return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <PixelMaskottchen t={t} spricht={spricht} P={P} freut={ctaAn} />
      <div style={{position: 'absolute', left: 210, top: 1420, fontFamily: SERIF, fontStyle: 'italic', fontWeight: 700, fontSize: 34, color: P.mute}}>try ai · probiert</div>
    </AbsoluteFill>
  );
  if (L.id === 'neon') {
    const cur = Math.floor(t * 2) % 2 === 0;
    return (
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <AbsoluteFill style={{backgroundImage: 'repeating-linear-gradient(0deg, rgba(0,0,0,0.22) 0 2px, transparent 2px 5px)', opacity: 0.5}} />
        {[[60, 360, 1, 1], [1020, 360, -1, 1], [60, 1210, 1, -1], [1020, 1210, -1, -1]].map(([x, y, sx, sy], i) => (
          <div key={i} style={{position: 'absolute', left: (x as number) - (sx === -1 ? 46 : 0), top: (y as number) - (sy === -1 ? 46 : 0), width: 46, height: 46,
            borderTop: sy === 1 ? `4px solid ${P.a1}` : undefined, borderBottom: sy === -1 ? `4px solid ${P.a1}` : undefined,
            borderLeft: sx === 1 ? `4px solid ${P.a1}` : undefined, borderRight: sx === -1 ? `4px solid ${P.a1}` : undefined, opacity: 0.8}} />
        ))}
        <div style={{position: 'absolute', left: 70, top: 1420, fontFamily: MONO, fontWeight: 700, fontSize: 34, color: P.a1, textShadow: `0 0 18px ${P.glow}`}}>
          {'> try_ai --demo'}<span style={{opacity: cur ? 1 : 0}}>█</span></div>
      </AbsoluteFill>
    );
  }
  if (L.id === 'bloecke') {
    // je Szenenwechsel faellt ein Block mit Federung auf den Stapel (Fortschritt), Farben im Wechsel
    const gefallen = szenen.filter((z) => z.s > 0.05 && z.s <= t).slice(0, 14);
    return (
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        {gefallen.map((z, i) => {
          const k = spring({frame: Math.max(0, Math.round((t - z.s) * fps)), fps, config: {damping: 9, stiffness: 120, mass: 0.8}});
          const reihe = Math.floor(i / 7), sp = i % 7;
          const x = 70 + sp * 112 + (reihe % 2) * 40, y = 1440 - reihe * 62;
          return <div key={i} style={{position: 'absolute', left: x, top: y - (1 - k) * 900, width: 104, height: 56, borderRadius: 8,
            background: i % 3 === 0 ? P.a1 : i % 3 === 1 ? P.a2 : P.ink, boxShadow: 'inset 0 -6px 0 rgba(0,0,0,0.18), 0 6px 10px rgba(0,0,0,0.12)',
            transform: `rotate(${(1 - k) * (rnd(i) * 30 - 15)}deg)`}} />;
        })}
      </AbsoluteFill>
    );
  }
  if (L.id === 'akte') return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <AbsoluteFill style={{border: `26px solid ${P.bg}`, boxShadow: `inset 0 0 0 4px ${P.rand}`}} />
      <div style={{position: 'absolute', left: 60, top: 196, opacity: titelAn ? 0 : 1, padding: '8px 22px', background: P.karte, border: `2px solid ${P.rand}`, fontFamily: MASCH, fontWeight: 700, fontSize: 30, color: P.ink, letterSpacing: 2}}>
        {`CASE FILE${fall ? ' · ' + fall.slice(0, 22) : ''}`}</div>
      <svg width="70" height="150" viewBox="0 0 30 64" style={{position: 'absolute', left: 900, top: 150, transform: 'rotate(12deg)'}}>
        <path d="M8 60 V10 a7 7 0 0 1 14 0 V52 a4 4 0 0 1 -8 0 V16" fill="none" stroke="#8C8C8C" strokeWidth="3.2" strokeLinecap="round" /></svg>
    </AbsoluteFill>
  );
  if (L.id === 'karte') {
    const k = Math.min(1, t / Math.max(1, dauer));
    const pkt = szenen.map((z) => 80 + (z.s / Math.max(1, dauer)) * 840);
    return (
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <svg width="1080" height="80" style={{position: 'absolute', left: 0, top: 206, opacity: titelAn ? 0 : 1}}>
          <line x1="80" y1="40" x2="920" y2="40" stroke={P.ink} strokeOpacity="0.25" strokeWidth="5" strokeDasharray="14 12" />
          <line x1="80" y1="40" x2={80 + 840 * k} y2="40" stroke={P.a1} strokeWidth="6" strokeDasharray="14 12" />
          {pkt.map((x, i) => <circle key={i} cx={x} cy="40" r={i <= idx ? 9 : 6} fill={i <= idx ? P.a1 : P.karte} stroke={P.ink} strokeWidth="2.5" />)}
          <text x={80 + 840 * k} y="22" textAnchor="middle" fontSize="28">📍</text>
        </svg>
        {ort ? <div style={{position: 'absolute', left: 70, top: 1420, fontFamily: SERIF, fontStyle: 'italic', fontWeight: 700, fontSize: 36, color: P.ink,
          background: 'rgba(243,232,204,0.85)', padding: '6px 18px'}}>{ort}{lat != null && lon != null ? `  ·  ${Math.abs(lat).toFixed(1)}°${lat >= 0 ? 'N' : 'S'} ${Math.abs(lon).toFixed(1)}°${lon >= 0 ? 'E' : 'W'}` : ''}</div> : null}
        <svg width="120" height="120" viewBox="0 0 100 100" style={{position: 'absolute', left: 860, top: 300, opacity: 0.75, transform: `rotate(${Math.sin(t * 0.6) * 8}deg)`}}>
          <circle cx="50" cy="50" r="44" fill="none" stroke={P.ink} strokeWidth="3" />
          <path d="M50 8 L58 50 L50 92 L42 50 Z" fill={P.a1} /><path d="M50 50 L58 50 L50 92 Z" fill={P.ink} />
          <text x="50" y="7" textAnchor="middle" fontSize="13" fill={P.ink} fontFamily="Georgia">N</text></svg>
      </AbsoluteFill>
    );
  }
  // zaehler: HUD mit Szenen-Zaehler und Zeitleiste (zaehlt nur Szenen und Laufzeit - keine erfundenen Zahlen)
  const n = Math.max(1, szenen.length), nr = Math.min(n, idx + 1);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 70, right: 140, top: 206, opacity: titelAn ? 0 : 1, display: 'flex', alignItems: 'center', gap: 18}}>
        <div style={{fontFamily: MONO, fontWeight: 800, fontSize: 34, color: P.a1, textShadow: `0 0 16px ${P.glow}`, minWidth: 170}}>{String(nr).padStart(2, '0')}/{String(n).padStart(2, '0')}</div>
        <div style={{flex: 1, height: 10, background: 'rgba(255,255,255,0.08)', borderRadius: 5, position: 'relative'}}>
          {szenen.map((z, i) => <div key={i} style={{position: 'absolute', left: `${(z.s / Math.max(1, dauer)) * 100}%`, top: -8, width: 4, height: 26, background: i <= idx ? P.a1 : P.mute}} />)}
          <div style={{height: '100%', width: `${Math.min(100, (t / Math.max(1, dauer)) * 100)}%`, background: P.a1, borderRadius: 5}} />
        </div>
      </div>
      <div style={{position: 'absolute', left: 70, top: 1426, fontFamily: MONO, fontWeight: 700, fontSize: 30, color: P.mute, letterSpacing: 3}}>{fall ? fall.slice(0, 26) : 'ARCHIVE'}</div>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- Wort-Captions je Look (aktives Wort markiert)
export const LookCaptions: React.FC<{L: LookDef; woerter: Wort[]; t: number; top?: number}> = ({L, woerter, t, top = 1200}) => {
  const P = L.pal;
  const jetzt = wortgruppe(woerter, t);
  if (!jetzt) return null;
  const {gruppe, aktiv} = jetzt;
  const txt = gruppe.map((w) => w.t.replace(/[*]/g, '')).join(' ');
  const g = passend(txt, 860, L.kanal === 'echoes' ? 70 : 60, 36, L.id === 'zaehler' ? 0.5 : 0.6, 2);
  return (
    <div style={{position: 'absolute', left: 70, right: 150, top, textAlign: 'center', ...kein}}>
      {gruppe.map((w, k) => {
        const akt = k === aktiv;
        const s: React.CSSProperties = {display: 'inline-block', margin: '0 8px 6px', padding: '2px 14px', fontSize: g, lineHeight: 1.18, transform: `scale(${akt ? 1.06 : 1})`};
        if (L.id === 'neon') Object.assign(s, {fontFamily: MONO, fontWeight: 800, color: akt ? '#04060A' : P.ink, background: akt ? P.a1 : 'rgba(4,6,10,0.6)', boxShadow: akt ? `0 0 24px ${P.glow}` : undefined});
        else if (L.id === 'bloecke') Object.assign(s, {fontFamily: ARCH, color: akt ? '#fff' : P.ink, background: akt ? P.a1 : 'rgba(255,255,255,0.75)', borderRadius: 8, transform: `rotate(${akt ? -2 : 0}deg) scale(${akt ? 1.06 : 1})`});
        else if (L.id === 'papier') Object.assign(s, {fontFamily: SANS, fontWeight: 900, color: P.ink, background: akt ? P.a2 : 'rgba(255,251,243,0.7)', borderRadius: 6});
        else if (L.id === 'akte') Object.assign(s, {fontFamily: MASCH, fontWeight: 700, color: akt ? '#FFF4DE' : P.ink, background: akt ? P.a1 : 'rgba(244,233,207,0.92)'});
        else if (L.id === 'karte') Object.assign(s, {fontFamily: SERIF, fontWeight: 900, fontStyle: akt ? 'italic' : 'normal', color: akt ? '#fff' : P.ink, background: akt ? P.a2 : 'rgba(243,232,204,0.92)', borderRadius: 4});
        else Object.assign(s, {fontFamily: ANTON, textTransform: 'uppercase', letterSpacing: 1, color: akt ? '#0E1114' : P.ink, background: akt ? P.a1 : 'rgba(14,17,20,0.75)'});
        return <span key={k} style={s}>{w.t.replace(/[*]/g, '')}</span>;
      })}
    </div>
  );
};

// ---------------------------------------------------------------- Cover (Frame 0): Hook vollstaendig, statisch ab Bild 0
// Groesste Ziffernfolge ("2,000" statt Tag "6"), bei Gleichstand die spaetere (Anzahl nach Jahreszahl)
const ersteZahl = (h: string) => (h.match(/\d[\d.,]*\d|\d/g) || []).reduce((m, z) => (z.replace(/\D/g, '').length >= m.replace(/\D/g, '').length ? z : m), '');
const laengstesWort = (h: string) => (h.replace(/\u00AD/g, '').split(/\s+/).map((w) => w.replace(/[^\wÄÖÜäöüß-]/g, '')).sort((a, b) => b.length - a.length)[0] || '');

export const Cover: React.FC<{L: LookDef; c: CoverProps; t: number; sprache?: string}> = ({L, c, t, sprache}) => {
  const P = L.pal;
  const de = sprache === 'de';
  const lt = Math.max(0, t - (c.s || 0));
  const atmen = 1 + 0.015 * Math.min(1, lt / Math.max(0.5, c.e));   // nur sanftes Nachziehen, Bild 0 ist fertig
  const hook = c.hook || '';
  const bereich = {position: 'absolute', left: 80, right: 160, ...kein} as React.CSSProperties;
  const hookText = (top: number, max: number, zeilen: number, farbe = P.ink, font = L.kopf, r = L.kopfR, extra: React.CSSProperties = {}) => {
    const flaeche = L.kanal === 'echoes';
    const [g, txt] = setzen(hook, flaeche ? 780 : 840, max, 60, r, zeilen);
    return <div style={{...bereich, top, fontFamily: font, fontWeight: 900, fontSize: g, lineHeight: 1.08, color: farbe, ...extra,
      ...(flaeche ? {background: P.dunkel ? 'rgba(14,17,20,0.92)' : `${P.karte}F2`, padding: '30px 30px', boxShadow: `10px 10px 0 ${P.a1}`} : {})}}>{txt}</div>;
  };
  const marke = (txt: string, top: number, farbe: string, dreh = -4) => (
    <div style={{position: 'absolute', left: 80, top, transform: `rotate(${dreh}deg)`, padding: '10px 26px', border: `5px solid ${farbe}`, color: farbe,
      fontFamily: L.kanal === 'echoes' ? MASCH : MONO, fontWeight: 800, fontSize: 38, letterSpacing: 4}}>{txt}</div>
  );
  const bild = c.bild ? (
    <AbsoluteFill>
      <Img src={staticFile(c.bild)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'sepia(0.45) contrast(1.15) brightness(0.55)', transform: `scale(${1.08 * atmen})`}} />
      <AbsoluteFill style={{background: `linear-gradient(180deg, ${P.bg}CC 0%, ${P.bg}88 45%, ${P.bg}F0 100%)`}} />
    </AbsoluteFill>
  ) : null;
  let inhalt: React.ReactNode = null;
  const lay = c.layout;
  if (lay === 'zahl') {
    const z = ersteZahl(hook) || (c.jahr ? String(c.jahr) : '');
    inhalt = <>
      <div style={{...bereich, top: 300, fontFamily: L.kanal === 'echoes' ? ANTON : ARCH, fontSize: passend(z, 840, 330, 120, 0.62, 1), color: P.a1, lineHeight: 1,
        WebkitTextStroke: L.kanal === 'echoes' ? `10px ${P.dunkel ? '#000' : P.karte}` : undefined, paintOrder: 'stroke fill',
        textShadow: P.dunkel ? `0 0 50px ${P.glow}` : `8px 8px 0 ${P.ink}22`}}>{z}</div>
      {hookText(740, 96, 5)}
    </>;
  } else if (lay === 'frage') {
    inhalt = <>
      <div style={{position: 'absolute', right: 150, top: 250, fontFamily: ARCH, fontSize: 560, color: P.a1, opacity: 0.18, lineHeight: 1}}>?</div>
      <div style={{...bereich, top: 430, padding: '50px 46px', background: P.karte, border: `4px solid ${P.ink}`, boxShadow: `14px 14px 0 ${P.a1}`, right: 170}}>
        {(() => {const [g, txt] = setzen(hook, 740, 92, 56, L.kopfR, 6); return <div style={{fontFamily: L.kopf, fontWeight: 900, fontSize: g, lineHeight: 1.1, color: P.ink, ...kein}}>{txt}</div>;})()}</div>
    </>;
  } else if (lay === 'split') {
    inhalt = <>
      <div style={{position: 'absolute', left: 0, right: 0, top: 220, height: 420, background: P.dunkel ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.06)'}} />
      <div style={{position: 'absolute', left: 80, top: 260, fontFamily: MONO, fontWeight: 800, fontSize: 40, color: P.bad, letterSpacing: 3}}>{de ? '✗ VORHER' : '✗ BEFORE'}</div>
      <div style={{position: 'absolute', left: 80, top: 560, fontFamily: MONO, fontWeight: 800, fontSize: 40, color: P.ok, letterSpacing: 3}}>{de ? '✓ NACHHER' : '✓ AFTER'}</div>
      {hookText(700, 104, 5)}
    </>;
  } else if (lay === 'prompt') {
    inhalt = <div style={{...bereich, top: 420, right: 170}}>
      <div style={{background: P.karte, border: `3px solid ${P.rand}`, borderRadius: 30, padding: '34px 36px', boxShadow: P.dunkel ? `0 0 40px ${P.glow}` : '0 24px 60px rgba(0,0,0,0.12)'}}>
        <div style={{fontFamily: MONO, fontSize: 28, color: P.mute, marginBottom: 20}}>{de ? 'Nachricht an die KI' : 'Message the AI'}</div>
        {(() => {const [g, txt] = setzen(hook, 760, 86, 56, L.kopfR, 6); return <div style={{fontFamily: L.kopf, fontWeight: 900, fontSize: g, lineHeight: 1.12, color: P.ink, ...kein}}>{txt}</div>;})()}
        <div style={{marginTop: 26, display: 'flex', justifyContent: 'flex-end'}}><div style={{width: 84, height: 84, borderRadius: 42, background: P.a1, color: P.dunkel ? '#000' : '#fff',
          fontSize: 46, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: SANS, fontWeight: 900}}>↑</div></div>
      </div></div>;
  } else if (lay === 'sticker') {
    const w = laengstesWort(hook);
    inhalt = <>
      <div style={{position: 'absolute', left: 80, top: 300, transform: 'rotate(-6deg)', background: P.a2, color: '#111', fontFamily: ARCH, fontSize: 44, padding: '14px 30px', borderRadius: 14,
        boxShadow: '6px 6px 0 rgba(0,0,0,0.25)'}}>TRY AI</div>
      {(() => {const [g, txt] = setzen(hook, 820, 112, 60, L.kopfR, 6); return <div style={{...bereich, top: 470, fontFamily: L.kopf, fontWeight: 900, fontSize: g, lineHeight: 1.08, color: P.ink}}>
        {txt.split(/\s+/).map((x, i) => <React.Fragment key={i}><span style={x.replace(/\u00AD/g, '').replace(/[^\wÄÖÜäöüß-]/g, '') === w ? {background: P.a2, color: '#111', padding: '0 8px'} : undefined}>{x}</span>{' '}</React.Fragment>)}</div>;})()}
    </>;
  } else if (lay === 'stempel') {
    inhalt = <>
      {hookText(520, 100, 6)}
      <div style={{position: 'absolute', left: 560, top: 300, transform: 'rotate(-10deg)', padding: '12px 30px', border: `7px double ${P.a1}`, color: P.a1, fontFamily: MASCH,
        fontWeight: 700, fontSize: 56, letterSpacing: 6, opacity: 0.9}}>{de ? 'ARCHIV' : 'ARCHIVE'}</div>
    </>;
  } else if (lay === 'karte') {
    inhalt = <>
      <svg width="1080" height="560" style={{position: 'absolute', left: 0, top: 220}}>
        {Array.from({length: 7}).map((_, i) => <line key={i} x1={i * 180} y1="0" x2={i * 180} y2="560" stroke={P.ink} strokeOpacity="0.15" strokeWidth="2" />)}
        {Array.from({length: 4}).map((_, i) => <line key={i} x1="0" y1={i * 180} x2="1080" y2={i * 180} stroke={P.ink} strokeOpacity="0.15" strokeWidth="2" />)}
        <path d="M120 420 C 300 200, 520 480, 700 250" fill="none" stroke={P.a1} strokeWidth="8" strokeDasharray="20 14" />
        <circle cx="700" cy="250" r="22" fill={P.a1} stroke={P.ink} strokeWidth="5" />
      </svg>
      {c.ort ? <div style={{position: 'absolute', left: 80, top: 790, fontFamily: SERIF, fontStyle: 'italic', fontWeight: 800, fontSize: 52, color: '#fff', background: P.a1, padding: '4px 20px', ...kein}}>{c.ort}</div> : null}
      {hookText(c.ort ? 890 : 820, 92, 5)}
    </>;
  } else {   // zitat
    inhalt = <>
      <div style={{position: 'absolute', left: 60, top: 220, fontFamily: SERIF, fontSize: 420, color: P.a1, lineHeight: 1, opacity: 0.85}}>“</div>
      {hookText(560, 98, 6, P.ink, SERIF, 0.52, {fontStyle: 'italic'})}
    </>;
  }
  return (
    <AbsoluteFill>
      {bild}
      <AbsoluteFill style={{transform: `scale(${atmen})`, transformOrigin: '50% 45%'}}>{inhalt}</AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- Keyword-CTA als Schlussbild
export const KeywordCta: React.FC<{L: LookDef; c: NonNullable<KwCta>; t: number}> = ({L, c, t}) => {
  const P = L.pal;
  const lt = t - c.s;
  if (lt < 0) return null;
  const k = interpolate(lt, [0, 0.25], [0, 1], {...clamp, easing: outE});
  const pop = interpolate(lt, [0.15, 0.32, 0.45], [0.4, 1.12, 1], clamp);
  const kontrast = Math.floor(lt / 2.4) % 2 === 1;
  const pfeil = Math.sin(lt * 7) * 14;
  const g = passend(c.wort, 700, 200, 60, L.kanal === 'echoes' && L.id === 'zaehler' ? 0.5 : 0.68, 1);
  return (
    <AbsoluteFill style={{background: kontrast ? P.ink : P.bg, opacity: k}}>
      <div style={{position: 'absolute', left: 80, right: 160, top: kontrast ? 740 : 520, textAlign: 'center', ...kein}}>
        <div style={{fontFamily: L.kanal === 'echoes' ? MASCH : MONO, fontWeight: 800, fontSize: 52, letterSpacing: 6, color: kontrast ? P.bg : P.mute}}>{c.label}</div>
        <div style={{marginTop: 26, display: 'inline-block', fontFamily: L.id === 'zaehler' ? ANTON : ARCH, fontSize: g, lineHeight: 1, color: P.dunkel ? '#000' : '#fff',
          background: P.a1, padding: '22px 44px', borderRadius: L.id === 'akte' ? 0 : 22, transform: `scale(${pop}) rotate(${L.id === 'bloecke' ? -3 : 0}deg)`,
          boxShadow: P.dunkel ? `0 0 60px ${P.glow}` : `12px 12px 0 ${P.ink}`}}>{c.wort}</div>
        <div style={{marginTop: 60, fontSize: 90, transform: `translate(${200 + pfeil}px, ${pfeil}px) rotate(-30deg)`}}>👉</div>
      </div>
    </AbsoluteFill>
  );
};
