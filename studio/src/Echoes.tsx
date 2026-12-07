// Echoes of the Past - Look v1 (07.12.2026). Ziel: besser als Try AI v7.
// Prinzip wie Try AI: grosser Aufhaenger, pro Satz ein neues Bild-Ereignis, Stempel, hochzaehlende Zahlen,
// Untertitel mit Schluesselwort, Abstimmung am Ende. Dazu fuer Geschichte: Zeitreise-Zaehler, Fallakte,
// echte Archivfotos (als ARCHIVE gekennzeichnet), KI-Bilder (als AI RECONSTRUCTION gekennzeichnet), Karte mit echten Koordinaten.
import React from 'react';
import {AbsoluteFill, Audio, Easing, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig, delayRender, continueRender} from 'remotion';

export type Wort = {s: number; e: number; t: string; hl?: boolean};
export type Beat = {
  s: number; e: number; art: 'foto' | 'titel' | 'zahl' | 'karte' | 'zitat';
  bild?: string; echt?: boolean; quelle?: string; titel?: string; unter?: string; stempel?: string;
  zahl?: string; zahlKlein?: string; lat?: number; lon?: number; ort?: string; zitat?: string;
};
export type EchoesProps = {
  audio: string; musik?: string | null; dauer: number; woerter: Wort[]; beats: Beat[];
  hook?: string; jahr?: number | null; ort?: string; fall?: string;
  cta?: {s: number; frage: string; a: string; b: string} | null; sfx?: {t: number; art: 'stempel' | 'woosh' | 'tick'}[];
};

const PAPIER = '#EFE3C8', TINTE = '#1B130B', GOLD = '#E6B441', ROT = '#B3261E', DUNKEL = '#0E0A06';
const KOPF = 'Anton, Impact, sans-serif';
const SERIF = '"Playfair Display", Georgia, serif';
const MASCH = '"Courier Prime", "Courier New", monospace';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const outE = Easing.bezier(0.22, 1, 0.36, 1);
const back = Easing.out(Easing.back(1.8));
const rnd = (i: number) => {const x = Math.sin(i * 12.9898) * 43758.5453; return x - Math.floor(x);};

// ---------------------------------------------------------------- Schriften
const Fonts: React.FC = () => (
  <style>{`
    @font-face{font-family:Anton;src:url(${staticFile('fonts/Anton-Regular.ttf')})}
    @font-face{font-family:"Playfair Display";src:url(${staticFile('fonts/PlayfairDisplay-VF.ttf')});font-weight:400 900}
    @font-face{font-family:"Playfair Display";font-style:italic;src:url(${staticFile('fonts/PlayfairDisplay-Italic-VF.ttf')});font-weight:400 900}
    @font-face{font-family:"Courier Prime";src:url(${staticFile('fonts/CourierPrime-Bold.ttf')});font-weight:700}
  `}</style>
);

// ---------------------------------------------------------------- Hintergrund: Archiv-Tisch, Staub, Korn, Vignette
const Hintergrund: React.FC<{t: number; f: number}> = ({t, f}) => (
  <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 40%, #3A2A18 0%, #1E150C 55%, ${DUNKEL} 100%)`, overflow: 'hidden'}}>
    <AbsoluteFill style={{opacity: 0.18, backgroundImage:
      'repeating-linear-gradient(0deg, rgba(255,230,180,0.07) 0 2px, transparent 2px 7px), repeating-linear-gradient(90deg, rgba(0,0,0,0.15) 0 1px, transparent 1px 9px)'}} />
    {Array.from({length: 26}).map((_, i) => {
      const x = (rnd(i) * 1080 + Math.sin(t * 0.3 + i) * 40) % 1080;
      const y = 1920 - ((t * (14 + rnd(i + 7) * 30) + rnd(i + 3) * 1920) % 2000);
      const g = 2 + rnd(i + 11) * 5;
      return <div key={i} style={{position: 'absolute', left: x, top: y, width: g, height: g, borderRadius: '50%', background: '#F6DFA8', opacity: 0.15 + rnd(i + 5) * 0.3, filter: 'blur(1px)'}} />;
    })}
    <AbsoluteFill style={{opacity: 0.09, backgroundImage: `radial-gradient(circle at ${(f * 37) % 100}% ${(f * 61) % 100}%, #fff 0 1px, transparent 1px)`, backgroundSize: '5px 5px'}} />
    <AbsoluteFill style={{boxShadow: 'inset 0 0 260px 90px rgba(0,0,0,0.85)'}} />
  </AbsoluteFill>
);

// ---------------------------------------------------------------- Einstieg: Zeitreise-Zaehler 2026 -> Jahr
const Zeitreise: React.FC<{t: number; jahr: number; ort?: string; hook?: string}> = ({t, jahr, ort, hook}) => {
  if (t > 1.95) return null;
  const k = interpolate(t, [0.05, 0.85], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const wert = Math.round(2026 - (2026 - jahr) * k);
  const zittern = k < 1 ? Math.sin(t * 90) * 4 : 0;
  const weg = interpolate(t, [1.6, 1.95], [1, 0], clamp);
  const klein = interpolate(t, [0.85, 1.15], [0, 1], {...clamp, easing: outE});
  return (
    <div style={{position: 'absolute', left: 0, width: 1080, top: 300 - klein * 120, textAlign: 'center', opacity: weg}}>
      <div style={{fontFamily: MASCH, fontWeight: 700, fontSize: 34, color: GOLD, letterSpacing: 8, opacity: 0.9}}>TRAVELLING BACK TO</div>
      <div style={{fontFamily: KOPF, fontSize: 230 - klein * 60, color: PAPIER, lineHeight: 1, transform: `translateX(${zittern}px)`,
        textShadow: `0 0 ${30 * (1 - k)}px ${GOLD}, 6px 6px 0 ${DUNKEL}`}}>{wert}</div>
      {ort ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontWeight: 700, fontSize: 52, color: GOLD, opacity: klein}}>{ort}</div> : null}
      {hook ? <div style={{margin: '26px auto 0', width: 900, fontFamily: KOPF, fontSize: 84, lineHeight: 1.05, color: PAPIER, opacity: klein,
        transform: `scale(${0.8 + 0.2 * klein})`, textShadow: `5px 5px 0 ${DUNKEL}`}}>{hook}</div> : null}
    </div>
  );
};

// ---------------------------------------------------------------- Fallakte-Reiter (nur kurz, keine Dauer-Plakette)
const Akte: React.FC<{t: number; fall?: string}> = ({t, fall}) => {
  if (!fall) return null;
  const a = interpolate(t, [3.0, 3.4, 6.5, 7.0], [0, 1, 1, 0], clamp);
  return a > 0 ? (
    <div style={{position: 'absolute', left: 60, top: 40, opacity: a, transform: `translateY(${(1 - a) * -30}px) rotate(-2deg)`,
      background: '#C9A36A', color: TINTE, fontFamily: MASCH, fontWeight: 700, fontSize: 30, padding: '8px 22px', borderRadius: '10px 10px 0 0',
      boxShadow: '4px 4px 0 rgba(0,0,0,0.5)'}}>CASE FILE · {fall}</div>
  ) : null;
};

// ---------------------------------------------------------------- Klebeband
const Band: React.FC<{x: number; y: number; r: number}> = ({x, y, r}) => (
  <div style={{position: 'absolute', left: x, top: y, width: 190, height: 52, background: 'rgba(236,222,180,0.82)', transform: `rotate(${r}deg)`,
    boxShadow: '0 2px 6px rgba(0,0,0,0.35)', clipPath: 'polygon(3% 0,97% 4%,100% 50%,96% 100%,2% 96%,0 50%)'}} />
);

// ---------------------------------------------------------------- Foto-Beat: Polaroid/Archivabzug mit Kamerafahrt
const Foto: React.FC<{b: Beat; t: number; i: number}> = ({b, t, i}) => {
  const lt = t - b.s, d = b.e - b.s;
  const ein = interpolate(lt, [0, 0.32], [0, 1], {...clamp, easing: back});
  const aus = interpolate(lt, [d - 0.18, d], [1, 0], clamp);
  const zoom = 1.04 + 0.12 * (i % 2 ? 1 - lt / d : lt / d);
  const dx = (i % 3 - 1) * 30 * (lt / d);
  const rot = (rnd(i) - 0.5) * 6;
  const W = 900, H = 1060;
  return (
    <div style={{position: 'absolute', left: (1080 - W) / 2 - 40, top: 250, width: W, height: H, opacity: aus,
      transform: `translateY(${(1 - ein) * 120}px) scale(${0.85 + 0.15 * ein}) rotate(${rot + (1 - ein) * 8}deg)`}}>
      <div style={{position: 'absolute', inset: 0, background: b.echt ? '#F4ECDA' : '#F7F4EE', padding: 22, paddingBottom: 92, boxShadow: '18px 22px 0 rgba(0,0,0,0.55)'}}>
        <div style={{width: '100%', height: '100%', overflow: 'hidden', background: '#111'}}>
          <Img src={staticFile(b.bild!)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${zoom}) translateX(${dx}px)`,
            filter: b.echt ? 'sepia(0.35) contrast(1.08)' : 'sepia(0.15) contrast(1.05) saturate(0.9)'}} />
        </div>
        <div style={{position: 'absolute', left: 30, right: 30, bottom: 22, display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          fontFamily: MASCH, fontWeight: 700, color: '#5A4630', fontSize: 28}}>
          <span>{b.echt ? 'ARCHIVE' : 'AI RECONSTRUCTION'}</span>
          <span style={{fontSize: 22, opacity: 0.8, maxWidth: 520, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>{b.quelle || ''}</span>
        </div>
      </div>
      <Band x={-50} y={-20} r={-24} /><Band x={W - 140} y={-14} r={21} />
      {b.titel ? <Schild text={b.titel} unter={b.unter} t={lt} /> : null}
    </div>
  );
};

// Schild ueber dem Bild: Zeitungs-Schlagzeile
const Schild: React.FC<{text: string; unter?: string; t: number}> = ({text, unter, t}) => {
  const p = interpolate(t, [0.12, 0.42], [0, 1], {...clamp, easing: back});
  return (
    <div style={{position: 'absolute', left: -20, right: -20, top: -130, display: 'flex', flexDirection: 'column', alignItems: 'center',
      transform: `scale(${0.6 + 0.4 * p}) rotate(${-2 + (1 - p) * -6}deg)`, opacity: p}}>
      <div style={{background: PAPIER, color: TINTE, fontFamily: KOPF, fontSize: 92, lineHeight: 1.02, padding: '8px 34px', textAlign: 'center',
        boxShadow: `9px 9px 0 ${DUNKEL}`, textTransform: 'uppercase', maxWidth: 940}}>{text}</div>
      {unter ? <div style={{marginTop: 10, background: ROT, color: PAPIER, fontFamily: SERIF, fontStyle: 'italic', fontWeight: 800, fontSize: 44,
        padding: '2px 24px', boxShadow: `6px 6px 0 ${DUNKEL}`}}>{unter}</div> : null}
    </div>
  );
};

// ---------------------------------------------------------------- Titel-Beat: grosse Zeitungsseite
const Titel: React.FC<{b: Beat; t: number}> = ({b, t}) => {
  const lt = t - b.s, d = b.e - b.s;
  const p = interpolate(lt, [0, 0.35], [0, 1], {...clamp, easing: back});
  const aus = interpolate(lt, [d - 0.18, d], [1, 0], clamp);
  return (
    <div style={{position: 'absolute', left: 70, width: 860, top: 430, opacity: aus, transform: `scale(${0.7 + 0.3 * p}) rotate(${(1 - p) * -10 + 1.5}deg)`,
      background: PAPIER, padding: '40px 46px 48px', boxShadow: `16px 18px 0 rgba(0,0,0,0.6)`}}>
      <div style={{fontFamily: MASCH, fontWeight: 700, fontSize: 26, color: '#6B5437', borderBottom: `4px double ${TINTE}`, paddingBottom: 8, display: 'flex', justifyContent: 'space-between'}}>
        <span>THE ECHO GAZETTE</span><span>EXTRA</span>
      </div>
      <div style={{fontFamily: KOPF, fontSize: 132, lineHeight: 0.98, color: TINTE, marginTop: 18, textTransform: 'uppercase'}}>{b.titel}</div>
      {b.unter ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontWeight: 700, fontSize: 50, color: ROT, marginTop: 14}}>{b.unter}</div> : null}
      <Band x={330} y={-30} r={-3} />
    </div>
  );
};

// ---------------------------------------------------------------- Zahl-Beat: hochzaehlen
const fmt = (raw: string, k: number) => {
  const m = raw.match(/^(\D*)(\d[\d,.]*)(.*)$/);
  if (!m) return raw;
  const n = parseFloat(m[2].replace(/,/g, ''));
  const v = Math.round(n * k);
  return m[1] + (m[2].includes(',') || n >= 10000 ? v.toLocaleString('en-US') : String(v)) + m[3];
};
const Zahl: React.FC<{b: Beat; t: number}> = ({b, t}) => {
  const lt = t - b.s, d = b.e - b.s;
  const p = interpolate(lt, [0, 0.3], [0, 1], {...clamp, easing: back});
  const k = interpolate(lt, [0.05, 0.9], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const aus = interpolate(lt, [d - 0.18, d], [1, 0], clamp);
  return (
    <div style={{position: 'absolute', left: 0, width: 1080, top: 520, textAlign: 'center', opacity: aus, transform: `scale(${0.5 + 0.5 * p})`}}>
      <div style={{fontFamily: KOPF, fontSize: 260, color: GOLD, lineHeight: 1, textShadow: `8px 8px 0 ${DUNKEL}, 0 0 60px rgba(230,180,65,0.35)`}}>{fmt(b.zahl || '', k)}</div>
      {b.zahlKlein ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontWeight: 800, fontSize: 64, color: PAPIER, marginTop: 6}}>{b.zahlKlein}</div> : null}
      {b.titel ? <div style={{fontFamily: MASCH, fontWeight: 700, fontSize: 34, color: GOLD, marginTop: 18, letterSpacing: 4}}>{b.titel}</div> : null}
    </div>
  );
};

// ---------------------------------------------------------------- Karten-Beat: alte Karte, Nadel faellt auf echte Koordinaten
type Land = {features: {geometry: {type: string; coordinates: number[][][] | number[][][][]}}[]};
const useLand = () => {
  const [land, setLand] = React.useState<Land | null>(null);
  const [h] = React.useState(() => delayRender('land'));
  React.useEffect(() => {fetch(staticFile('data/land.geojson')).then((r) => r.json()).then((j) => {setLand(j); continueRender(h);}).catch(() => continueRender(h));}, [h]);
  return land;
};
const Karte: React.FC<{b: Beat; t: number; land: Land | null}> = ({b, t, land}) => {
  const lt = t - b.s, d = b.e - b.s;
  const ein = interpolate(lt, [0, 0.3], [0, 1], {...clamp, easing: outE});
  const aus = interpolate(lt, [d - 0.18, d], [1, 0], clamp);
  const lat = b.lat ?? 0, lon = b.lon ?? 0;
  const zoom = interpolate(lt, [0.2, Math.min(d, 2.2)], [1, 5.5], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const W = 900, H = 1000;
  const proj = (lo: number, la: number) => [(lo + 180) / 360 * W, (90 - la) / 180 * (W / 2)];
  const [px, py] = proj(lon, lat);
  const pfade = React.useMemo(() => {
    if (!land) return [] as string[];
    const out: string[] = [];
    for (const f of land.features) {
      const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates as number[][][]] : (f.geometry.coordinates as number[][][][]);
      for (const poly of polys) for (const ring of poly) out.push('M' + ring.map(([lo, la]) => proj(lo, la).map((v) => v.toFixed(1)).join(',')).join('L') + 'Z');
    }
    return out;
  }, [land]);
  const nadel = interpolate(lt, [Math.min(d, 2.2) - 0.2, Math.min(d, 2.2) + 0.15], [0, 1], {...clamp, easing: back});
  return (
    <div style={{position: 'absolute', left: 90, top: 300, width: W, height: H, opacity: aus * ein, background: '#D9C7A0', boxShadow: '16px 18px 0 rgba(0,0,0,0.55)',
      overflow: 'hidden', border: `10px solid ${PAPIER}`}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
        <g transform={`translate(${W / 2} ${H / 2}) scale(${zoom}) translate(${-px} ${-py})`}>
          {Array.from({length: 13}).map((_, i) => <line key={'a' + i} x1={i * W / 12} y1={0} x2={i * W / 12} y2={W / 2} stroke="#8B7350" strokeWidth={1.2 / zoom} opacity={0.5} />)}
          {Array.from({length: 7}).map((_, i) => <line key={'b' + i} x1={0} y1={i * W / 12} x2={W} y2={i * W / 12} stroke="#8B7350" strokeWidth={1.2 / zoom} opacity={0.5} />)}
          {pfade.map((p, i) => <path key={i} d={p} fill="#9C7B4A" stroke="#3E2D1A" strokeWidth={2.5 / zoom} />)}
          <circle cx={px} cy={py} r={(18 + 10 * Math.sin(lt * 6)) / zoom} fill="none" stroke={ROT} strokeWidth={4 / zoom} opacity={nadel} />
        </g>
      </svg>
      <svg width={70} height={96} viewBox="0 0 70 96" style={{position: 'absolute', left: W / 2 - 35, top: H / 2 - 92 - (1 - nadel) * 220, opacity: nadel, filter: 'drop-shadow(5px 7px 0 rgba(0,0,0,0.45))'}}>
        <path d="M35 94 C35 94 4 52 4 33 A31 31 0 1 1 66 33 C66 52 35 94 35 94Z" fill={ROT} stroke={TINTE} strokeWidth={4} />
        <circle cx={35} cy={33} r={11} fill={PAPIER} />
      </svg>
      {b.ort ? <div style={{position: 'absolute', left: 0, right: 0, bottom: 40, textAlign: 'center', opacity: nadel}}>
        <span style={{background: PAPIER, color: TINTE, fontFamily: KOPF, fontSize: 70, padding: '4px 26px', boxShadow: `6px 6px 0 ${DUNKEL}`, textTransform: 'uppercase'}}>{b.ort}</span>
      </div> : null}
      <div style={{position: 'absolute', right: 26, top: 22, fontFamily: SERIF, fontSize: 60, color: '#5A4630', opacity: 0.7, transform: `rotate(${lt * 20}deg)`}}>✦</div>
    </div>
  );
};

// ---------------------------------------------------------------- Zitat-Beat: Schreibmaschine
const Zitat: React.FC<{b: Beat; t: number}> = ({b, t}) => {
  const lt = t - b.s, d = b.e - b.s;
  const ein = interpolate(lt, [0, 0.25], [0, 1], {...clamp, easing: outE});
  const aus = interpolate(lt, [d - 0.18, d], [1, 0], clamp);
  const z = b.zitat || '';
  const n = Math.round(interpolate(lt, [0.2, Math.max(0.6, d * 0.7)], [0, z.length], clamp));
  return (
    <div style={{position: 'absolute', left: 90, width: 900, top: 420, opacity: ein * aus, background: PAPIER, padding: '50px 54px', boxShadow: '16px 18px 0 rgba(0,0,0,0.55)', transform: 'rotate(-1.5deg)'}}>
      <div style={{fontFamily: SERIF, fontSize: 140, color: ROT, lineHeight: 0.5, height: 60}}>“</div>
      <div style={{fontFamily: MASCH, fontWeight: 700, fontSize: 50, color: TINTE, lineHeight: 1.3, minHeight: 300}}>{z.slice(0, n)}<span style={{opacity: Math.sin(lt * 12) > 0 ? 1 : 0}}>▌</span></div>
      {b.quelle ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontWeight: 700, fontSize: 36, color: '#6B5437', marginTop: 18, textAlign: 'right'}}>— {b.quelle}</div> : null}
    </div>
  );
};

// ---------------------------------------------------------------- Stempel: knallt drauf, Bild wackelt
const Stempel: React.FC<{text: string; s: number; e: number; t: number}> = ({text, s, e, t}) => {
  const lt = t - s;
  const d = Math.min(3, e - s);
  if (lt < 0 || lt > d) return null;
  const p = interpolate(lt, [0, 0.12], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const aus = interpolate(lt, [d - 0.25, d], [1, 0], clamp);
  return (
    <div style={{position: 'absolute', left: 0, width: 1080, top: 930, display: 'flex', justifyContent: 'center', opacity: aus}}>
      <div style={{border: `10px solid ${ROT}`, color: ROT, fontFamily: KOPF, fontSize: 110, padding: '0 34px', letterSpacing: 6, borderRadius: 12,
        transform: `scale(${2.4 - 1.4 * p}) rotate(-12deg)`, opacity: 0.88 * p, mixBlendMode: 'multiply', background: 'rgba(239,227,200,0.35)',
        textShadow: '0 0 1px rgba(179,38,30,0.6)'}}>{text}</div>
    </div>
  );
};

// ---------------------------------------------------------------- Untertitel: wie Try AI, Schluesselwort gold + Serif-Kursiv
const bloecke = (w: Wort[]) => {
  const out: Wort[][] = []; let cur: Wort[] = [];
  for (const x of w) {
    const len = cur.reduce((n, y) => n + y.t.length + 1, 0) + x.t.length;
    if (cur.length && (cur.length >= 3 || len > 16 || x.s - cur[cur.length - 1].e > 0.35)) {out.push(cur); cur = [];}
    cur.push(x);
    if (/[.!?,:;]$/.test(x.t)) {out.push(cur); cur = [];}
  }
  if (cur.length) out.push(cur);
  return out;
};
const Untertitel: React.FC<{woerter: Wort[]; t: number}> = ({woerter, t}) => {
  const bl = React.useMemo(() => bloecke(woerter), [woerter]);
  const i = bl.findIndex((b, k) => t >= b[0].s - 0.03 && t < Math.min(bl[k + 1]?.[0].s ?? 1e9, b[b.length - 1].e + 0.45));
  if (i < 0) return null;
  const b = bl[i];
  const p = interpolate(t, [b[0].s - 0.03, b[0].s + 0.14], [0, 1], {...clamp, easing: back});
  return (
    <div style={{position: 'absolute', left: 40, width: 880, top: 1395, textAlign: 'center', transform: `scale(${0.85 + 0.15 * p})`, opacity: Math.min(1, p * 2)}}>
      <span style={{fontFamily: KOPF, fontSize: 92, lineHeight: 1.08, WebkitTextStroke: `16px ${DUNKEL}`, paintOrder: 'stroke fill', textTransform: 'uppercase'}}>
        {b.map((w, k) => {
          const an = t >= w.s - 0.02;
          const pop = interpolate(t, [w.s - 0.02, w.s + 0.12], [0, 1], {...clamp, easing: back});
          return <span key={k} style={{display: 'inline-block', color: w.hl ? GOLD : PAPIER, opacity: an ? 1 : 0.35,
            transform: `scale(${an ? 0.8 + 0.2 * pop : 0.92})`, fontFamily: w.hl ? SERIF : KOPF, fontStyle: w.hl ? 'italic' : 'normal',
            fontWeight: w.hl ? 900 : 400, textTransform: w.hl ? 'none' : 'uppercase', fontSize: w.hl ? 100 : 92,
            marginRight: k < b.length - 1 ? 18 : 0}}>{w.t.replace(/[*]/g, '')}</span>;
        })}
      </span>
    </div>
  );
};

// ---------------------------------------------------------------- Abstimmung am Ende (wie Try AI "YOUR CALL")
const Abstimmung: React.FC<{c: NonNullable<EchoesProps['cta']>; t: number}> = ({c, t}) => {
  const lt = t - c.s;
  if (lt < 0) return null;
  const p = (k: number) => interpolate(lt, [0.1 + k * 0.18, 0.45 + k * 0.18], [0, 1], {...clamp, easing: back});
  const karte = (txt: string, b: string, k: number, farbe: string) => (
    <div style={{display: 'flex', alignItems: 'center', gap: 22, background: PAPIER, padding: '18px 26px', boxShadow: `8px 8px 0 ${DUNKEL}`,
      transform: `translateX(${(1 - p(k)) * (k ? 700 : -700)}px) rotate(${k ? 1.5 : -1.5}deg)`, width: 860}}>
      <span style={{fontFamily: KOPF, fontSize: 90, color: farbe, width: 70}}>{b}</span>
      <span style={{fontFamily: SERIF, fontWeight: 800, fontSize: 48, color: TINTE, lineHeight: 1.1}}>{txt}</span>
    </div>
  );
  return (
    <div style={{position: 'absolute', left: 60, top: 300, display: 'flex', flexDirection: 'column', gap: 30}}>
      <div style={{fontFamily: KOPF, fontSize: 104, color: GOLD, lineHeight: 1, transform: `scale(${p(0)})`, textShadow: `6px 6px 0 ${DUNKEL}`, textTransform: 'uppercase', width: 880}}>{c.frage}</div>
      {karte(c.a, 'A', 1, ROT)}
      {karte(c.b, 'B', 2, '#2F5D8A')}
      <div style={{fontFamily: MASCH, fontWeight: 700, fontSize: 40, color: PAPIER, opacity: p(3)}}>COMMENT A OR B 👇</div>
    </div>
  );
};

// ---------------------------------------------------------------- Uebergang: Filmriss-Blitz bei jedem Schnitt
const Blitz: React.FC<{beats: Beat[]; t: number}> = ({beats, t}) => {
  const n = beats.find((b) => t >= b.s && t < b.s + 0.12);
  if (!n) return null;
  const a = interpolate(t - n.s, [0, 0.12], [0.5, 0], clamp);
  return <AbsoluteFill style={{background: '#FFF3D6', opacity: a, mixBlendMode: 'screen'}} />;
};

// ---------------------------------------------------------------- Komposition
export const Echoes: React.FC<EchoesProps> = (p) => {
  const f = useCurrentFrame(), {fps} = useVideoConfig();
  const t = f / fps;
  const land = useLand();
  const beat = p.beats.findIndex((b) => t >= b.s && t < b.e);
  const b = beat >= 0 ? p.beats[beat] : null;
  const intro = p.jahr && t < 1.85;
  const wackel = p.beats.some((x) => x.stempel && t - x.s - 0.25 > 0 && t - x.s - 0.25 < 0.15) ? Math.sin(t * 120) * 6 : 0;
  return (
    <AbsoluteFill style={{background: DUNKEL}}>
      <Fonts />
      <Hintergrund t={t} f={f} />
      <AbsoluteFill style={{transform: `translate(${wackel}px, ${wackel * 0.6}px)`}}>
        {!intro && b ? (
          b.art === 'foto' && b.bild ? <Foto b={b} t={t} i={beat} /> :
          b.art === 'titel' ? <Titel b={b} t={t} /> :
          b.art === 'zahl' ? <Zahl b={b} t={t} /> :
          b.art === 'karte' ? <Karte b={b} t={t} land={land} /> :
          b.art === 'zitat' ? <Zitat b={b} t={t} /> : null
        ) : null}
        {p.beats.filter((x) => x.stempel).map((x, i) => <Stempel key={i} text={x.stempel!} s={Math.max(x.s, p.jahr ? 1.85 : 0) + 0.25} e={x.e} t={t} />)}
      </AbsoluteFill>
      {p.jahr ? <Zeitreise t={t} jahr={p.jahr} ort={p.ort} hook={p.hook} /> : null}
      <Akte t={t} fall={p.fall} />
      {p.cta && t >= p.cta.s ? <Abstimmung c={p.cta} t={t} /> : null}
      <Untertitel woerter={p.woerter} t={t} />
      <Blitz beats={p.beats} t={t} />
      <Audio src={staticFile(p.audio)} />
      {p.musik ? <Audio src={staticFile(p.musik)} volume={(fr) => interpolate(fr / fps, [0, 1, p.dauer - 1.5, p.dauer], [0, 0.16, 0.16, 0], clamp)} /> : null}
      {(p.sfx || []).map((s, i) => (
        <Sequence key={i} from={Math.max(0, Math.round(s.t * fps))} durationInFrames={Math.round(1.5 * fps)}>
          <Audio src={staticFile(`sfx/${s.art}.wav`)} volume={s.art === 'stempel' ? 0.8 : 0.45} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
