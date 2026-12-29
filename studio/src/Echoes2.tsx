// Echoes of the Past - Look v2 (07.12.2026, nach Nicos Kritik: "mehr BAM, mehr Variation, schaerfer, bessere Sounds").
// Regeln aus Try-AI-LESSONS: Frame 0 = Konflikt im Vollbild mit Bewegung; alle 2-4 s ein neues Element; nichts steht still;
// kein Bild-Look zweimal hintereinander; SFX nur auf sichtbare Ereignisse; Musik mit Melodie, unter der Stimme leiser,
// Stille vor der Aufloesung; kein Dauer-Logo; nicht fast-schwarz.
import React from 'react';
import {AbsoluteFill, Audio, Easing, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig, delayRender, continueRender} from 'remotion';
import {Cover, CoverProps, KeywordCta, KwCta, LOOKS, LookCaptions, LookDeko, LookFonts, LookGrund} from './Look';

export type Wort = {s: number; e: number; t: string; hl?: boolean};
export type Beat = {
  s: number; e: number; art: 'foto' | 'titel' | 'zahl' | 'karte' | 'zitat' | 'wort';
  variante?: 'voll' | 'polaroid' | 'lupe' | 'split' | 'film'; trans?: 'zoom' | 'whip' | 'flash' | 'drop';
  bild?: string; bw?: number; bh?: number; echt?: boolean; bild2?: string; echt2?: boolean; quelle?: string;
  titel?: string; unter?: string; stempel?: string; zahl?: string; zahlKlein?: string;
  lat?: number; lon?: number; ort?: string; zitat?: string; worte?: string[];
};
export type Echoes2Props = {
  audio: string; musik?: string | null; dauer: number; woerter: Wort[]; beats: Beat[];
  hook?: string; held?: string | null; jahr?: number | null; ort?: string; fall?: string; sprache?: string;
  cta?: {s: number; frage: string; a: string; b: string} | null;
  sfx?: {t: number; f: string; v: number}[]; shakes?: number[];
  look?: string | null; cover?: CoverProps | null; kw?: KwCta;   // S3
};

// S3: Farben je Look (Komponenten lesen diese Variablen beim Rendern, wie T in TryStudio)
const STANDARD = {PAPIER: '#F1E6CC', TINTE: '#1B130B', GOLD: '#F2B53A', ROT: '#D2322A', DUNKEL: '#120C07', MITTEL: '#6E4E2A', TIEF: '#2A1C0E', KARTE_BG: '#CDB78C', LAND: '#8E6B3C'};
const LOOK_FARBEN: Record<string, typeof STANDARD> = {
  akte: {PAPIER: '#F4E9CF', TINTE: '#2A1F12', GOLD: '#E2B53E', ROT: '#A3271F', DUNKEL: '#1C140C', MITTEL: '#B89B66', TIEF: '#5B4527', KARTE_BG: '#D9C49A', LAND: '#9C7A45'},
  karte: {PAPIER: '#F3E8CC', TINTE: '#1F2A36', GOLD: '#E0B04A', ROT: '#B5442E', DUNKEL: '#16202B', MITTEL: '#3E5A74', TIEF: '#16202B', KARTE_BG: '#E6D7B0', LAND: '#7E9A6A'},
  zaehler: {PAPIER: '#F2E9D8', TINTE: '#101418', GOLD: '#FFB000', ROT: '#E5484D', DUNKEL: '#0B0E11', MITTEL: '#232B33', TIEF: '#0B0E11', KARTE_BG: '#1E252C', LAND: '#3A4652'},
};
let {PAPIER, TINTE, GOLD, ROT, DUNKEL, MITTEL, TIEF, KARTE_BG, LAND} = STANDARD;
const KOPF = 'Anton, Impact, sans-serif';
const SERIF = '"Playfair Display", Georgia, serif';
const MASCH = '"Courier Prime", "Courier New", monospace';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const outE = Easing.bezier(0.16, 1, 0.3, 1);
const back = Easing.out(Easing.back(1.7));
const rnd = (i: number) => {const x = Math.sin(i * 12.9898) * 43758.5453; return x - Math.floor(x);};

const Fonts: React.FC = () => (
  <style>{`
    @font-face{font-family:Anton;src:url(${staticFile('fonts/Anton-Regular.ttf')})}
    @font-face{font-family:"Playfair Display";src:url(${staticFile('fonts/PlayfairDisplay-VF.ttf')});font-weight:400 900}
    @font-face{font-family:"Playfair Display";font-style:italic;src:url(${staticFile('fonts/PlayfairDisplay-Italic-VF.ttf')});font-weight:400 900}
    @font-face{font-family:"Courier Prime";src:url(${staticFile('fonts/CourierPrime-Bold.ttf')});font-weight:700}
  `}</style>
);

// ---------------------------------------------------------------- Grund: warmes Archiv-Licht (nicht fast-schwarz), Staub, Lichtleck
const Grund: React.FC<{t: number; puls?: number}> = ({t, puls = 0}) => (
  <AbsoluteFill style={{background: `radial-gradient(ellipse at ${50 + Math.sin(t * 0.4) * 12}% ${38 + Math.cos(t * 0.3) * 8}%, #8A6236 0%, #4A3218 48%, #22170C 100%)`, filter: `brightness(${1 + puls * 0.35})`}}>
    <AbsoluteFill style={{opacity: 0.22, backgroundImage: 'repeating-linear-gradient(0deg, rgba(255,230,180,0.08) 0 2px, transparent 2px 7px)'}} />
  </AbsoluteFill>
);

const Staub: React.FC<{t: number; f: number}> = ({t, f}) => (
  <AbsoluteFill style={{pointerEvents: 'none'}}>
    {Array.from({length: 22}).map((_, i) => {
      const x = (rnd(i) * 1080 + Math.sin(t * 0.35 + i) * 50) % 1080;
      const y = 1920 - ((t * (18 + rnd(i + 7) * 34) + rnd(i + 3) * 1920) % 2000);
      const g = 2 + rnd(i + 11) * 5;
      return <div key={i} style={{position: 'absolute', left: x, top: y, width: g, height: g, borderRadius: '50%', background: '#FFE7B0', opacity: 0.12 + rnd(i + 5) * 0.28, filter: 'blur(1px)'}} />;
    })}
    <AbsoluteFill style={{opacity: 0.07, backgroundImage: `radial-gradient(circle at ${(f * 37) % 100}% ${(f * 61) % 100}%, #fff 0 1px, transparent 1px)`, backgroundSize: '4px 4px'}} />
    <AbsoluteFill style={{background: `radial-gradient(circle at ${85 + Math.sin(t * 0.7) * 10}% ${12 + Math.cos(t * 0.5) * 6}%, rgba(255,150,60,${0.16 + 0.08 * Math.sin(t * 1.3)}) 0%, transparent 45%)`, mixBlendMode: 'screen'}} />
    <AbsoluteFill style={{boxShadow: 'inset 0 0 220px 60px rgba(0,0,0,0.6)'}} />
  </AbsoluteFill>
);

// ---------------------------------------------------------------- Eingang: jeder Beat kommt anders rein (Variation)
const Eingang: React.FC<{b: Beat; t: number; children: React.ReactNode}> = ({b, t, children}) => {
  const lt = t - b.s, d = b.e - b.s;
  // 12.12. (Trockenlauf): jeder Eingang war bei Bild 0 unlesbar (whip/drop ausserhalb, zoom 1,7x + Unschaerfe, flash weiss)
  // -> der erste Beat steht ab Bild 0 fertig da, Frame 0 zeigt den Hook
  const k = b.s < 0.05 ? 1 : interpolate(lt, [0, 0.24], [0, 1], {...clamp, easing: outE});
  const aus = interpolate(lt, [d - 0.08, d], [1, 0.0], clamp);
  let tf = '', filt = '';
  if (b.trans === 'whip') {tf = `translateX(${(1 - k) * 1100}px) skewX(${(1 - k) * -14}deg)`; filt = `blur(${(1 - k) * 26}px)`;}
  else if (b.trans === 'zoom') {tf = `scale(${1 + (1 - k) * 0.7})`; filt = `blur(${(1 - k) * 20}px)`;}
  else if (b.trans === 'drop') {tf = `translateY(${(1 - k) * -900}px) rotate(${(1 - k) * -9}deg)`;}
  else if (b.trans === 'glitch') {
    const g = lt < 0.15 ? 1 - lt / 0.15 : 0, j = Math.sin(lt * 220) * 24 * g;
    tf = `translateX(${j}px) scale(${1.04 - 0.04 * k})`;
    filt = g > 0 ? `drop-shadow(${14 * g}px 0 0 rgba(255,0,60,0.8)) drop-shadow(${-14 * g}px 0 0 rgba(0,230,255,0.8)) contrast(${1 + 0.4 * g})` : '';
  }
  else {tf = `scale(${1.1 - 0.1 * k})`;}
  return <AbsoluteFill style={{transform: tf, filter: filt || undefined, opacity: aus}}>{children}</AbsoluteFill>;
};

// ---------------------------------------------------------------- Bild füllt den ganzen Screen (Nico 08.12.: kein Streifen in der Mitte)
// Querformat: Vollbild-Ausschnitt mit langsamer Kamerafahrt quer übers Bild (q = Fortschritt 0..1). Nur sehr kleine Bilder
// bleiben eingepasst mit unscharfem Hintergrund, damit nichts verpixelt.
const Scharf: React.FC<{src: string; bw?: number; bh?: number; zoom: number; dx: number; dy: number; grade: string; q?: number; links?: boolean}> = ({src, bw, bh, zoom, dx, dy, grade, q, links}) => {
  const hoch = bw && bh ? bh / bw >= 1.3 || (bw >= 1600 && bh >= 1600) : false;
  const winzig = !!(bw && bh && bh < 620);
  const fahrt = q === undefined ? 50 : links ? 22 + 56 * q : 78 - 56 * q;
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: '#000'}}>
      {winzig ? <Img src={staticFile(src)} style={{position: 'absolute', inset: -80, width: 1240, height: 2080, objectFit: 'cover', filter: `blur(38px) brightness(0.55) ${grade}`}} /> : null}
      <Img src={staticFile(src)} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: winzig ? 'contain' : 'cover',
        objectPosition: hoch || winzig ? '50% 40%' : `${fahrt}% 45%`,
        transform: `scale(${zoom}) translate(${dx}px, ${dy}px)`, filter: grade}} />
    </AbsoluteFill>
  );
};

const Etikett: React.FC<{b: Beat; lt: number; oben?: number}> = ({b, lt, oben = 1500}) => {
  const a = interpolate(lt, [0.25, 0.45, 1.8, 2.1], [0, 1, 1, 0], clamp);
  return a > 0 ? (
    <div style={{position: 'absolute', right: 50, top: oben, opacity: a, fontFamily: MASCH, fontWeight: 700, fontSize: 24, color: PAPIER,
      background: 'rgba(0,0,0,0.55)', padding: '6px 14px', letterSpacing: 2}}>{b.echt ? LX.echt : LX.ki}</div>
  ) : null;
};

const fit = (s: string, max: number, breite = 960) => Math.min(max, Math.floor(breite / (Math.max(1, s.length) * 0.74)));
// Schlagzeile: Woerter knallen einzeln rein
const Knall: React.FC<{text: string; lt: number; top: number; groesse?: number; farbe?: string}> = ({text, lt, top, groesse = 128, farbe = PAPIER}) => {
  const w = text.split(/\s+/).filter(Boolean);
  return (
    <div style={{position: 'absolute', left: 60, right: 60, top, display: 'flex', flexWrap: 'wrap', gap: '0 26px', justifyContent: 'center'}}>
      {w.map((x, i) => {
        const p = interpolate(lt, [0.1 + i * 0.09, 0.28 + i * 0.09], [0, 1], {...clamp, easing: back});
        const letzt = i === w.length - 1 && w.length > 1;
        return <span key={i} style={{fontFamily: KOPF, fontSize: fit(x, groesse, 940), lineHeight: 1.02, textTransform: 'uppercase', color: letzt ? GOLD : farbe,
          opacity: p, display: 'inline-block', transform: `scale(${2.2 - 1.2 * p}) rotate(${(1 - p) * (i % 2 ? 8 : -8)}deg)`,
          WebkitTextStroke: `14px ${DUNKEL}`, paintOrder: 'stroke fill', textShadow: '0 10px 30px rgba(0,0,0,0.6)'}}>{x}</span>;
      })}
    </div>
  );
};

// ---------------------------------------------------------------- Foto-Varianten
const Voll: React.FC<{b: Beat; t: number; i: number}> = ({b, t, i}) => {
  const lt = t - b.s, d = b.e - b.s, q = lt / d;
  const rein = i % 2 === 0;
  const zoom = rein ? 1.02 + 0.16 * q : 1.18 - 0.14 * q;
  return (
    <AbsoluteFill>
      <Scharf src={b.bild!} bw={b.bw} bh={b.bh} zoom={zoom} dx={(i % 3 - 1) * 40 * q} dy={-20 * q} q={q} links={i % 2 === 1}
        grade={b.echt ? 'sepia(0.3) contrast(1.15) saturate(0.85)' : 'contrast(1.08) saturate(0.95)'} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0.55) 0%, transparent 30%, transparent 62%, rgba(0,0,0,0.7) 100%)'}} />
      {b.titel ? <Knall text={b.titel} lt={lt} top={190} /> : null}
      <Etikett b={b} lt={lt} oben={b.titel ? 440 : 200} />
    </AbsoluteFill>
  );
};

const Band: React.FC<{x: number; y: number; r: number}> = ({x, y, r}) => (
  <div style={{position: 'absolute', left: x, top: y, width: 190, height: 52, background: 'rgba(240,226,186,0.85)', transform: `rotate(${r}deg)`,
    boxShadow: '0 2px 6px rgba(0,0,0,0.35)', clipPath: 'polygon(3% 0,97% 4%,100% 50%,96% 100%,2% 96%,0 50%)'}} />
);

const Abzug: React.FC<{src: string; echt?: boolean; zoom: number; rot: number; x: number; y: number; w: number; h: number; dunkel?: number}> = ({src, echt, zoom, rot, x, y, w, h, dunkel = 0}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w, height: h, transform: `rotate(${rot}deg)`, background: '#F6EEDC', padding: 20, paddingBottom: 80,
    boxShadow: '16px 22px 0 rgba(0,0,0,0.5)', filter: dunkel ? `brightness(${1 - dunkel})` : undefined}}>
    <div style={{width: '100%', height: '100%', overflow: 'hidden', background: '#111'}}>
      <Img src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${zoom})`, filter: echt ? 'sepia(0.35) contrast(1.1)' : 'contrast(1.05)'}} />
    </div>
    <div style={{position: 'absolute', left: 26, bottom: 22, fontFamily: MASCH, fontWeight: 700, color: '#5A4630', fontSize: 26}}>{echt ? LX.echt : LX.ki}</div>
  </div>
);

const Polaroid: React.FC<{b: Beat; t: number; i: number}> = ({b, t, i}) => {
  const lt = t - b.s, d = b.e - b.s;
  const wurf = interpolate(lt, [0, 0.3], [0, 1], {...clamp, easing: back});
  const rot = (rnd(i) - 0.5) * 8;
  return (
    <AbsoluteFill>
      {b.bild2 ? <Abzug src={b.bild2} echt={b.echt2} zoom={1.05} rot={-rot * 1.4 + 6} x={110} y={330} w={860} h={1000} dunkel={0.35} /> : null}
      <div style={{position: 'absolute', inset: 0, transform: `translate(${(1 - wurf) * 500}px, ${(1 - wurf) * 300}px) rotate(${(1 - wurf) * 25}deg) scale(${1 + (1 - wurf) * 0.3})`}}>
        <Abzug src={b.bild!} echt={b.echt} zoom={1.04 + 0.1 * lt / d} rot={rot} x={80} y={300} w={920} h={1080} />
        <Band x={40} y={270} r={-22} /><Band x={820} y={282} r={20} />
      </div>
      {b.titel ? <Knall text={b.titel} lt={lt} top={120} groesse={112} /> : null}
    </AbsoluteFill>
  );
};

const Lupe: React.FC<{b: Beat; t: number}> = ({b, t}) => {
  const lt = t - b.s, d = b.e - b.s;
  const q = interpolate(lt, [0.2, d], [0, 1], {...clamp, easing: Easing.inOut(Easing.sin)});
  const cx = 320 + 440 * q, cy = 760 + Math.sin(q * Math.PI) * -220 + 260 * q, r = 250;
  const grade = b.echt ? 'sepia(0.3) contrast(1.15)' : 'contrast(1.08)';
  const ein = interpolate(lt, [0.15, 0.4], [0, 1], {...clamp, easing: back});
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', inset: 0, filter: 'brightness(0.42) blur(2px)'}}><Scharf src={b.bild!} bw={b.bw} bh={b.bh} zoom={1.05} dx={0} dy={0} grade={grade} /></div>
      <div style={{position: 'absolute', inset: 0, clipPath: `circle(${r * ein}px at ${cx}px ${cy}px)`}}>
        <div style={{position: 'absolute', inset: 0, transform: `scale(2.1)`, transformOrigin: `${cx}px ${cy}px`}}>
          <Scharf src={b.bild!} bw={b.bw} bh={b.bh} zoom={1.05} dx={0} dy={0} grade={grade} />
        </div>
      </div>
      <div style={{position: 'absolute', left: cx - r * ein - 14, top: cy - r * ein - 14, width: (r * ein + 14) * 2, height: (r * ein + 14) * 2, borderRadius: '50%',
        border: `16px solid ${GOLD}`, boxShadow: '0 0 0 6px #3A2810, 0 20px 50px rgba(0,0,0,0.7), inset 0 0 40px rgba(255,255,255,0.25)'}} />
      <div style={{position: 'absolute', left: cx + r * 0.62, top: cy + r * 0.62, width: 46, height: 240, background: 'linear-gradient(90deg,#3A2810,#7A5426,#3A2810)',
        borderRadius: 18, transform: 'rotate(-45deg)', transformOrigin: 'top center', opacity: ein}} />
      {b.titel ? <Knall text={b.titel} lt={lt} top={170} /> : null}
      <Etikett b={b} lt={lt} oben={1260} />
    </AbsoluteFill>
  );
};

const Split: React.FC<{b: Beat; t: number}> = ({b, t}) => {
  const lt = t - b.s, d = b.e - b.s, q = lt / d;
  const a = interpolate(lt, [0, 0.25], [0, 1], {...clamp, easing: outE});
  const c = interpolate(lt, [0.12, 0.37], [0, 1], {...clamp, easing: outE});
  const halb = (src: string, echt: boolean | undefined, top: number, k: number, von: number, z: number) => (
    <div style={{position: 'absolute', left: 0, top, width: 1080, height: 950, overflow: 'hidden', transform: `translateX(${(1 - k) * von}px)`}}>
      <Img src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${z})`, filter: echt ? 'sepia(0.3) contrast(1.15)' : 'contrast(1.06)'}} />
    </div>
  );
  return (
    <AbsoluteFill style={{background: DUNKEL}}>
      {halb(b.bild!, b.echt, 0, a, -1100, 1.05 + 0.1 * q)}
      {halb(b.bild2 || b.bild!, b.echt2, 970, c, 1100, 1.15 - 0.1 * q)}
      <div style={{position: 'absolute', left: 0, right: 0, top: 950, height: 20, background: GOLD, transform: `scaleX(${c})`}} />
      {b.titel ? <div style={{position: 'absolute', left: 0, right: 0, top: 880, display: 'flex', justifyContent: 'center'}}>
        <span style={{background: PAPIER, color: TINTE, fontFamily: KOPF, fontSize: 96, padding: '4px 30px', textTransform: 'uppercase', boxShadow: `8px 8px 0 ${DUNKEL}`,
          transform: `scale(${interpolate(lt, [0.3, 0.5], [0, 1], {...clamp, easing: back})}) rotate(-2deg)`}}>{b.titel}</span>
      </div> : null}
    </AbsoluteFill>
  );
};

const Film: React.FC<{b: Beat; t: number; f: number}> = ({b, t, f}) => {
  const lt = t - b.s, d = b.e - b.s;
  const y = interpolate(lt, [0, d], [60, -60]);
  const flacker = 0.9 + rnd(f) * 0.15;
  const loch = (seite: 'left' | 'right') => (
    <div style={{position: 'absolute', [seite]: 0, top: -200, width: 90, height: 2400, transform: `translateY(${(lt * 220) % 120}px)`,
      backgroundImage: 'repeating-linear-gradient(180deg, transparent 0 40px, #E8DCC0 40px 80px, transparent 80px 120px)', backgroundSize: '50px 120px',
      backgroundPosition: 'center', backgroundRepeat: 'repeat-y', opacity: 0.9}} />
  );
  return (
    <AbsoluteFill style={{background: '#0B0907'}}>
      {loch('left')}{loch('right')}
      <div style={{position: 'absolute', left: 110, right: 110, top: 300 + y, height: 1180, overflow: 'hidden', border: '6px solid #2A2218', filter: `brightness(${flacker})`}}>
        <Img src={staticFile(b.bild!)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${1.05 + 0.08 * lt / d})`,
          filter: b.echt ? 'sepia(0.5) contrast(1.2)' : 'sepia(0.25) contrast(1.1)'}} />
        <AbsoluteFill style={{background: `linear-gradient(${rnd(f) * 360}deg, rgba(255,255,255,${rnd(f + 1) * 0.06}) 0%, transparent 60%)`}} />
      </div>
      <div style={{position: 'absolute', left: 120, top: 220 + y, fontFamily: MASCH, fontWeight: 700, fontSize: 30, color: GOLD, letterSpacing: 6}}>
        REEL {String(Math.floor(b.s) + 1).padStart(2, '0')} · {b.echt ? LX.echt : LX.ki}</div>
      {b.titel ? <Knall text={b.titel} lt={lt} top={1300} groesse={104} /> : null}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- Grafik-Beats
const Wortwand: React.FC<{b: Beat; t: number; held?: string | null}> = ({b, t, held}) => {
  const lt = t - b.s;
  const w = (b.worte && b.worte.length ? b.worte : (b.titel || '').split(/\s+/)).slice(0, 4);
  return (
    <AbsoluteFill style={{background: ROT}}>
      {held ? <Img src={staticFile(held)} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', opacity: 0.25, filter: 'grayscale(1) contrast(1.4) blur(3px)', mixBlendMode: 'multiply'}} /> : null}
      <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 45%, rgba(0,0,0,0) 0%, rgba(0,0,0,0.55) 100%)'}} />
      <div style={{position: 'absolute', left: 40, right: 40, top: 420, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 0}}>
        {w.map((x, i) => {
          const p = interpolate(lt, [i * 0.22, i * 0.22 + 0.14], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
          return <div key={i} style={{fontFamily: KOPF, fontSize: fit(x, x.length > 8 ? 190 : 250, 960), lineHeight: 0.98, textTransform: 'uppercase',
            color: i === w.length - 1 ? GOLD : PAPIER, opacity: p, transform: `scale(${3 - 2 * p})`, filter: `blur(${(1 - p) * 10}px)`,
            WebkitTextStroke: `16px ${DUNKEL}`, paintOrder: 'stroke fill'}}>{x}</div>;
        })}
      </div>
    </AbsoluteFill>
  );
};

const Zeitung: React.FC<{b: Beat; t: number}> = ({b, t}) => {
  const lt = t - b.s, d = b.e - b.s;
  const p = interpolate(lt, [0, 0.5], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const drift = interpolate(lt, [0.5, d], [1, 1.06], clamp);
  return (
    <AbsoluteFill style={{background: `radial-gradient(circle, ${MITTEL} 0%, ${TIEF} 100%)`}}>
      <div style={{position: 'absolute', left: 70, width: 940, top: 380, transform: `rotate(${(1 - p) * 720 - 2}deg) scale(${(0.05 + 0.95 * p) * drift})`,
        background: PAPIER, padding: '40px 46px 50px', boxShadow: '20px 24px 0 rgba(0,0,0,0.55)'}}>
        <div style={{fontFamily: MASCH, fontWeight: 700, fontSize: 28, color: '#6B5437', borderBottom: `5px double ${TINTE}`, paddingBottom: 10, display: 'flex', justifyContent: 'space-between'}}>
          <span>{LX.zeitung}</span><span>EXTRA · EXTRA</span></div>
        <div style={{fontFamily: KOPF, fontSize: 140, lineHeight: 0.96, color: TINTE, marginTop: 20, textTransform: 'uppercase'}}>{b.titel}</div>
        {b.unter ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontWeight: 800, fontSize: 54, color: ROT, marginTop: 16}}>{b.unter}</div> : null}
        <div style={{display: 'flex', gap: 20, marginTop: 26}}>{[0, 1, 2].map((k) => <div key={k} style={{flex: 1, height: 150, backgroundImage:
          'repeating-linear-gradient(180deg, #8C7A5C 0 6px, transparent 6px 16px)', opacity: 0.55}} />)}</div>
      </div>
    </AbsoluteFill>
  );
};

const fmt = (raw: string, k: number) => {
  const m = raw.match(/^(\D*)(\d[\d,.]*)(.*)$/);
  if (!m) return raw;
  // Dezimalzahlen ('99,9994', '3.5') und Jahreszahlen nicht hochzaehlen/umformatieren (Fehler 08.12.: '999,994')
  if (/[,.]\d{1,2}$|[,.]\d{4,}/.test(m[2]) || /^(1[0-9]|20)\d\d$/.test(m[2])) return raw;
  const n = parseFloat(m[2].replace(/,/g, ''));
  const v = Math.round(n * k);
  return m[1] + (m[2].includes(',') || n >= 10000 ? v.toLocaleString('en-US') : String(v)) + m[3];
};
const Zahl: React.FC<{b: Beat; t: number}> = ({b, t}) => {
  const lt = t - b.s;
  const k = interpolate(lt, [0.05, 0.85], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const schlag = interpolate(lt, [0.85, 0.95, 1.2], [1, 1.18, 1], clamp);
  const glow = interpolate(lt, [0.85, 1.4], [1, 0.3], clamp);
  return (
    <AbsoluteFill style={{background: `radial-gradient(circle at 50% 42%, rgba(242,181,58,${0.55 * glow}) 0%, ${MITTEL} 45%, ${TIEF} 100%)`}}>
      {Array.from({length: 16}).map((_, i) => (
        <div key={i} style={{position: 'absolute', left: 540, top: 800, width: 1400, height: 14, background: 'rgba(255,220,150,0.08)', transformOrigin: '0 50%',
          transform: `rotate(${i * 22.5 + lt * 12}deg)`}} />
      ))}
      <div style={{position: 'absolute', left: 0, width: 1080, top: 560, textAlign: 'center', transform: `scale(${schlag})`}}>
        <div style={{fontFamily: KOPF, fontSize: 300, color: GOLD, lineHeight: 1, WebkitTextStroke: `14px ${DUNKEL}`, paintOrder: 'stroke fill'}}>{fmt(b.zahl || '', k)}</div>
        {b.zahlKlein ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontWeight: 900, fontSize: 76, color: PAPIER, marginTop: 4, textShadow: `5px 5px 0 ${DUNKEL}`}}>{b.zahlKlein}</div> : null}
      </div>
    </AbsoluteFill>
  );
};

type Land = {features: {geometry: {type: string; coordinates: number[][][] | number[][][][]}}[]};
const useLand = () => {
  const [land, setLand] = React.useState<Land | null>(null);
  const [h] = React.useState(() => delayRender('land'));
  React.useEffect(() => {fetch(staticFile('data/land.geojson')).then((r) => r.json()).then((j) => {setLand(j); continueRender(h);}).catch(() => continueRender(h));}, [h]);
  return land;
};
const Karte: React.FC<{b: Beat; t: number; land: Land | null}> = ({b, t, land}) => {
  const lt = t - b.s, d = b.e - b.s;
  const lat = b.lat ?? 0, lon = b.lon ?? 0;
  const zoom = interpolate(lt, [0.1, Math.min(d, 1.8)], [1, 6], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const W = 1080, H = 1920;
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
  const nadel = interpolate(lt, [Math.min(d, 1.8) - 0.15, Math.min(d, 1.8) + 0.12], [0, 1], {...clamp, easing: back});
  return (
    <AbsoluteFill style={{background: KARTE_BG}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
        <g transform={`translate(${W / 2} ${H / 2 - 100}) scale(${zoom}) translate(${-px} ${-py})`}>
          {Array.from({length: 13}).map((_, i) => <line key={'a' + i} x1={i * W / 12} y1={0} x2={i * W / 12} y2={W / 2} stroke="#7A6240" strokeWidth={1.2 / zoom} opacity={0.5} />)}
          {Array.from({length: 7}).map((_, i) => <line key={'b' + i} x1={0} y1={i * W / 12} x2={W} y2={i * W / 12} stroke="#7A6240" strokeWidth={1.2 / zoom} opacity={0.5} />)}
          {pfade.map((p, i) => <path key={i} d={p} fill={LAND} stroke="#3E2D1A" strokeWidth={2.5 / zoom} />)}
          <circle cx={px} cy={py} r={(22 + 14 * Math.sin(lt * 7)) / zoom} fill="none" stroke={ROT} strokeWidth={5 / zoom} opacity={nadel} />
        </g>
      </svg>
      <AbsoluteFill style={{boxShadow: 'inset 0 0 200px 40px rgba(60,40,15,0.6)'}} />
      <svg width={90} height={124} viewBox="0 0 70 96" style={{position: 'absolute', left: W / 2 - 45, top: H / 2 - 100 - 118 - (1 - nadel) * 300, opacity: nadel, filter: 'drop-shadow(6px 8px 0 rgba(0,0,0,0.45))'}}>
        <path d="M35 94 C35 94 4 52 4 33 A31 31 0 1 1 66 33 C66 52 35 94 35 94Z" fill={ROT} stroke={TINTE} strokeWidth={4} />
        <circle cx={35} cy={33} r={11} fill={PAPIER} />
      </svg>
      {b.ort ? <div style={{position: 'absolute', left: 0, right: 0, top: 1060, textAlign: 'center', opacity: nadel}}>
        <span style={{background: PAPIER, color: TINTE, fontFamily: KOPF, fontSize: 86, padding: '6px 30px', boxShadow: `8px 8px 0 ${DUNKEL}`, textTransform: 'uppercase'}}>{b.ort}</span>
      </div> : null}
    </AbsoluteFill>
  );
};

const Zitat: React.FC<{b: Beat; t: number}> = ({b, t}) => {
  const lt = t - b.s, d = b.e - b.s;
  const z = b.zitat || '';
  const n = Math.round(interpolate(lt, [0.15, Math.max(0.6, d * 0.65)], [0, z.length], clamp));
  return (
    <AbsoluteFill style={{background: `radial-gradient(circle, ${MITTEL} 0%, ${TIEF} 100%)`}}>
      <div style={{position: 'absolute', left: 80, width: 920, top: 360, background: PAPIER, padding: '56px 58px', boxShadow: '18px 22px 0 rgba(0,0,0,0.55)', transform: 'rotate(-1.5deg)'}}>
        <div style={{fontFamily: SERIF, fontSize: 160, color: ROT, lineHeight: 0.5, height: 70}}>“</div>
        <div style={{fontFamily: MASCH, fontWeight: 700, fontSize: 56, color: TINTE, lineHeight: 1.28, minHeight: 320}}>{z.slice(0, n)}<span style={{opacity: Math.sin(lt * 12) > 0 ? 1 : 0}}>▌</span></div>
        {b.quelle ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontWeight: 700, fontSize: 40, color: '#6B5437', marginTop: 18, textAlign: 'right'}}>— {b.quelle}</div> : null}
      </div>
    </AbsoluteFill>
  );
};

const Stempel: React.FC<{text: string; s: number; e: number; t: number}> = ({text, s, e, t}) => {
  const lt = t - s, d = Math.min(2.6, e - s);
  if (lt < 0 || lt > d) return null;
  const p = interpolate(lt, [0, 0.1], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const aus = interpolate(lt, [d - 0.2, d], [1, 0], clamp);
  return (
    <div style={{position: 'absolute', left: 0, width: 1080, top: 900, display: 'flex', justifyContent: 'center', opacity: aus}}>
      <div style={{border: `12px solid ${ROT}`, color: ROT, fontFamily: KOPF, fontSize: 130, padding: '0 40px', letterSpacing: 8, borderRadius: 14,
        transform: `scale(${2.6 - 1.6 * p}) rotate(-12deg)`, opacity: 0.92 * p, background: 'rgba(241,230,204,0.75)'}}>{text}</div>
    </div>
  );
};

// ---------------------------------------------------------------- Einstieg: Vollbild + Hook knallt rein + Jahr rollt
const Einstieg: React.FC<{p: Echoes2Props; t: number}> = ({p, t}) => {
  if (t > 2.0) return null;
  const aus = interpolate(t, [1.75, 2.0], [1, 0], clamp);
  const k = interpolate(t, [0.1, 1.0], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const jahr = p.jahr || null;
  return (
    <AbsoluteFill style={{opacity: aus}}>
      {p.held ? <Scharf src={p.held} zoom={1.3 - 0.15 * t / 2} dx={0} dy={0} grade="sepia(0.35) contrast(1.2) brightness(0.75)" /> : <Grund t={t} />}
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0.25), rgba(0,0,0,0.65))'}} />
      {jahr ? <div style={{position: 'absolute', left: 0, right: 0, top: 230, textAlign: 'center'}}>
        <span style={{fontFamily: KOPF, fontSize: 150, color: GOLD, WebkitTextStroke: `12px ${DUNKEL}`, paintOrder: 'stroke fill', letterSpacing: 6}}>{jahr}</span>
        {p.ort ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontWeight: 800, fontSize: 52, color: PAPIER, opacity: k, textShadow: `4px 4px 0 ${DUNKEL}`}}>{p.ort}</div> : null}
      </div> : null}
      {p.hook ? <Knall text={p.hook} lt={t + 0.6} top={760} groesse={170} /> : null}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- Untertitel (Schluesselwort gold, Serif-Kursiv)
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
  const i = bl.findIndex((b, k) => t >= b[0].s - 0.03 && t < Math.min(bl[k + 1]?.[0].s ?? 1e9, b[b.length - 1].e + 0.4));
  if (i < 0) return null;
  const b = bl[i];
  const p = interpolate(t, [b[0].s - 0.03, b[0].s + 0.12], [0, 1], {...clamp, easing: back});
  return (
    <div style={{position: 'absolute', left: 40, width: 1000, top: 1300, textAlign: 'center', transform: `scale(${0.85 + 0.15 * p})`, opacity: Math.min(1, p * 2)}}>
      <span style={{fontFamily: KOPF, fontSize: 88, lineHeight: 1.08, WebkitTextStroke: `16px ${DUNKEL}`, paintOrder: 'stroke fill', textTransform: 'uppercase'}}>
        {b.map((w, k) => {
          const an = t >= w.s - 0.02;
          const pop = interpolate(t, [w.s - 0.02, w.s + 0.1], [0, 1], {...clamp, easing: back});
          return <span key={k} style={{display: 'inline-block', color: w.hl ? GOLD : '#FFFFFF', opacity: an ? 1 : 0.4,
            transform: `scale(${an ? 0.82 + 0.18 * pop : 0.92})`, fontFamily: w.hl ? SERIF : KOPF, fontStyle: w.hl ? 'italic' : 'normal',
            fontWeight: w.hl ? 900 : 400, textTransform: w.hl ? 'none' : 'uppercase', fontSize: w.hl ? 98 : 88,
            marginRight: k < b.length - 1 ? 18 : 0}}>{w.t.replace(/[*]/g, '')}</span>;
        })}
      </span>
    </div>
  );
};

const Abstimmung: React.FC<{c: NonNullable<Echoes2Props['cta']>; t: number}> = ({c, t}) => {
  const lt = t - c.s;
  if (lt < 0) return null;
  const p = (k: number) => interpolate(lt, [0.05 + k * 0.16, 0.35 + k * 0.16], [0, 1], {...clamp, easing: back});
  const karte = (txt: string, b: string, k: number, farbe: string) => (
    <div style={{display: 'flex', alignItems: 'center', gap: 24, background: PAPIER, padding: '20px 28px', boxShadow: `10px 10px 0 ${DUNKEL}`,
      transform: `translateX(${(1 - p(k)) * (k % 2 ? 1100 : -1100)}px) rotate(${k % 2 ? 1.5 : -1.5}deg)`, width: 900}}>
      <span style={{fontFamily: KOPF, fontSize: 96, color: farbe, width: 74}}>{b}</span>
      <span style={{fontFamily: SERIF, fontWeight: 800, fontSize: 50, color: TINTE, lineHeight: 1.1}}>{txt}</span>
    </div>
  );
  return (
    <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 35%, #7A2A1E 0%, #2A120C 100%)'}}>
      <div style={{position: 'absolute', left: 60, top: 300, display: 'flex', flexDirection: 'column', gap: 34}}>
        <div style={{fontFamily: KOPF, fontSize: 116, color: GOLD, lineHeight: 1, transform: `scale(${p(0)})`, WebkitTextStroke: `12px ${DUNKEL}`, paintOrder: 'stroke fill', textTransform: 'uppercase', width: 940}}>{c.frage}</div>
        {karte(c.a, 'A', 1, ROT)}
        {karte(c.b, 'B', 2, '#2F5D8A')}
        <div style={{fontFamily: MASCH, fontWeight: 700, fontSize: 44, color: PAPIER, opacity: p(3), marginTop: 6}}>{LX.kommentar}</div>
      </div>
    </AbsoluteFill>
  );
};

// Blitz bei 'flash'-Uebergaengen, Lichtstreifen bei 'whip'
const Uebergang: React.FC<{beats: Beat[]; t: number}> = ({beats, t}) => {
  const n = beats.find((b) => t >= b.s && t < b.s + 0.16);
  if (!n || n.s < 0.05) return null;   // kein Blitz/Wischer auf Bild 0
  const lt = t - n.s;
  if (n.trans === 'flash') return <AbsoluteFill style={{background: '#FFF6E0', opacity: interpolate(lt, [0, 0.16], [0.95, 0], clamp)}} />;
  if (n.trans === 'whip') return <AbsoluteFill style={{background: 'linear-gradient(90deg, transparent, rgba(255,240,210,0.5), transparent)', opacity: interpolate(lt, [0, 0.16], [0.9, 0], clamp),
    transform: `translateX(${interpolate(lt, [0, 0.16], [600, -600])}px)`}} />;
  if (n.trans === 'glitch') return (
    <AbsoluteFill style={{opacity: interpolate(lt, [0, 0.15], [1, 0], clamp), mixBlendMode: 'screen'}}>
      {[0.12, 0.31, 0.47, 0.66, 0.83].map((y, i) => (
        <div key={i} style={{position: 'absolute', left: 0, right: 0, top: `${(y + Math.sin(lt * 90 + i) * 0.03) * 100}%`, height: 10 + i * 7,
          background: i % 2 ? 'rgba(0,230,255,0.55)' : 'rgba(255,0,60,0.55)', transform: `translateX(${Math.sin(lt * 140 + i * 2) * 80}px)`}} />
      ))}
    </AbsoluteFill>
  );
  return <AbsoluteFill style={{background: '#000', opacity: interpolate(lt, [0, 0.1], [0.35, 0], clamp)}} />;
};

const TEXTE_E = {
  en: {echt: 'REAL PHOTO', ki: 'AI RECONSTRUCTION', zeitung: 'THE ECHO GAZETTE', kommentar: 'COMMENT A OR B 👇'},
  de: {echt: 'ECHTES BILD', ki: 'KI-REKONSTRUKTION', zeitung: 'DAS ECHO-BLATT', kommentar: 'KOMMENTIER A ODER B 👇'},
};
let LX = TEXTE_E.en;

// ---------------------------------------------------------------- Komposition
export const Echoes2: React.FC<Echoes2Props> = (p) => {
  LX = p.sprache === 'de' ? TEXTE_E.de : TEXTE_E.en;
  const L = p.look ? LOOKS[p.look] || null : null;
  ({PAPIER, TINTE, GOLD, ROT, DUNKEL, MITTEL, TIEF, KARTE_BG, LAND} = (L && LOOK_FARBEN[L.id]) || STANDARD);
  const f = useCurrentFrame(), {fps} = useVideoConfig();
  const t = f / fps;
  const land = useLand();
  const idx = p.beats.findIndex((b) => t >= b.s && t < b.e);
  const b = idx >= 0 ? p.beats[idx] : null;
  const coverAn = !!(L && p.cover && t < p.cover.e);   // S3: Frame 0 = Cover mit vollem Hook statt Einstieg
  const intro = L && p.cover ? coverAn : t < 1.95;
  const kwAn = !!(L && p.kw && t >= p.kw.s);
  const karteBeat = p.beats.find((x) => x.lat != null);
  const stoss = (p.shakes || []).reduce((a, s) => {const d = t - s; return d >= 0 && d < 0.3 ? Math.max(a, (1 - d / 0.3) * 22) : a;}, 0);
  const sx = stoss * Math.sin(t * 95), sy = stoss * Math.cos(t * 77) * 0.7;
  const wortBeat = b && b.art === 'wort';
  const ctaAn = (p.cta && t >= p.cta.s && !(L && p.kw)) || kwAn;
  const spricht = React.useMemo(() => {
    const n = Math.ceil(p.dauer * fps) + 2, a = new Array(n).fill(false);
    for (const w of p.woerter) for (let k = Math.floor((w.s - 0.1) * fps); k <= Math.ceil((w.e + 0.2) * fps); k++) if (k >= 0 && k < n) a[k] = true;
    return a;
  }, [p.woerter, p.dauer, fps]);
  const musikVol = (fr: number) => {
    const tt = fr / fps;
    const basis = spricht[fr] ? 0.1 : 0.22;
    const start = interpolate(tt, [0, 0.4, 2, 3], [0.25, 0.25, 0.12, 1], clamp);
    const stille = p.cta ? interpolate(tt, [p.cta.s - 0.7, p.cta.s - 0.35, p.cta.s, p.cta.s + 0.1], [1, 0, 0, 1.3], clamp) : 1;
    const ende = interpolate(tt, [p.dauer - 1.2, p.dauer], [1, 0], clamp);
    return Math.min(0.3, basis * (tt < 3 ? Math.max(start, 0.5) : 1) * stille * ende);
  };
  return (
    <AbsoluteFill style={{background: DUNKEL}}>
      <Fonts />
      {L ? <LookFonts /> : null}
      {L ? <LookGrund L={L} t={t} /> : <Grund t={t} puls={stoss / 22} />}
      <AbsoluteFill style={{transform: `translate(${sx}px, ${sy}px) scale(${1 + stoss / 900})`}}>
        {!intro && b && !ctaAn ? (
          <Eingang b={b} t={t}>
            {b.art === 'foto' && b.bild ? (
              b.variante === 'polaroid' ? <Polaroid b={b} t={t} i={idx} /> :
              b.variante === 'lupe' ? <Lupe b={b} t={t} /> :
              b.variante === 'split' ? <Split b={b} t={t} /> :
              b.variante === 'film' ? <Film b={b} t={t} f={f} /> : <Voll b={b} t={t} i={idx} />
            ) :
            b.art === 'titel' ? <Zeitung b={b} t={t} /> :
            b.art === 'zahl' ? <Zahl b={b} t={t} /> :
            b.art === 'karte' ? <Karte b={b} t={t} land={land} /> :
            b.art === 'zitat' ? <Zitat b={b} t={t} /> :
            b.art === 'wort' ? <Wortwand b={b} t={t} held={p.held} /> : null}
          </Eingang>
        ) : null}
        {!ctaAn ? p.beats.filter((x) => x.stempel).map((x, i) => <Stempel key={i} text={x.stempel!} s={Math.max(x.s, 1.95) + 0.3} e={x.e} t={t} />) : null}
        {L && p.cover ? (coverAn ? <Cover L={L} c={{...p.cover, bild: p.cover.bild ?? p.held, jahr: p.cover.jahr ?? p.jahr, ort: p.cover.ort ?? p.ort}} t={t} sprache={p.sprache} /> : null) : <Einstieg p={p} t={t} />}
        {ctaAn && !kwAn && p.cta ? <Abstimmung c={p.cta} t={t} /> : null}
      </AbsoluteFill>
      {!L || L.id === 'akte' ? <Staub t={t} f={f} /> : null}
      {L ? <LookDeko L={L} t={t} dauer={p.dauer} spricht={spricht[f] || false} szenen={p.beats} ctaAn={kwAn} idx={Math.max(0, idx)} fall={p.fall} ort={p.ort}
        lat={karteBeat?.lat ?? null} lon={karteBeat?.lon ?? null}
        titelAn={!intro && !ctaAn && b?.art === 'foto' && !!b.titel && ['polaroid', 'lupe', 'voll', undefined].includes(b.variante)} /> : null}
      {!intro && !wortBeat && !kwAn ? (L ? <LookCaptions L={L} woerter={p.woerter} t={t} /> : <Untertitel woerter={p.woerter} t={t} />) : null}
      {kwAn && L ? <KeywordCta L={L} c={p.kw!} t={t} /> : null}
      {kwAn && L ? <LookCaptions L={L} woerter={p.woerter} t={t} /> : null}
      <Uebergang beats={p.beats} t={t} />
      <Audio src={staticFile(p.audio)} />
      {p.musik ? <Audio src={staticFile(p.musik)} loop volume={musikVol} /> : null}
      {(p.sfx || []).map((s, i) => (
        <Sequence key={i} from={Math.max(0, Math.round(s.t * fps))} durationInFrames={Math.round(2.5 * fps)}>
          <Audio src={staticFile(s.f)} volume={s.v * 0.45} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
