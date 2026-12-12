// Try AI - "AI Tricks" (07.12.2026). Look nach Nicos Folgen 4 v9b / 5 v3: heller bunter Verlauf, Sticker-Titel mit Klebeband,
// knallende Riesentypo, dunkle Karten, Roboter-Maskottchen (nur bei Reaktionen, kein Dauer-Icon: LESSONS #60/#67),
// Untertitel weiss + gelbes Serif-Kursiv-Schluesselwort. Jeder Trick wird echt ausgefuehrt: Vorher/Nachher-Chat mit echten Antworten.
import React from 'react';
import {AbsoluteFill, Audio, Easing, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

export type TWort = {s: number; e: number; t: string; hl?: boolean};
export type TBeat = {
  s: number; e: number; art: 'hook' | 'chat' | 'prompt' | 'vergleich' | 'schritte' | 'wort' | 'zahl' | 'symbol';
  // Nico 12.12.: geteilte Einstellungen - basis_s/basis_e = Zeit der Originalszene (Animation laeuft weiter),
  // zoom = Punch-in auf ein Detail, symbol = Icon zum gesprochenen Wort
  basis_s?: number; basis_e?: number; zoom?: {k: number; x: number; y: number}; icon?: string; wort?: string; folge?: string;
  sticker?: string[]; seite?: 'schlecht' | 'gut'; worte?: string[]; schritte?: string[]; stempel?: string; zahl?: string; zahlKlein?: string;
  robo?: 'froh' | 'meh' | 'wow';
};
export type TryProps = {
  audio: string; musik?: string | null; dauer: number; woerter: TWort[]; beats: TBeat[];
  hook: string[]; aufgabe: string; promptSchlecht: string; promptGut: string; antwortSchlecht: string; antwortGut: string; trick: string;
  cta?: {s: number; frage: string; a: string; b: string} | null;
  sprache?: string;
  serie?: string;
  stil?: {palette?: string; hook?: string; uebergang?: string; chat?: string; muster?: string};
  sfx?: {t: number; f: string; v: number}[]; shakes?: number[];
};

const FONT = '"Archivo Black", "Arial Black", sans-serif';
const SERIF = '"Playfair Display", Georgia, serif';
const MONO = '"JetBrains Mono", Consolas, monospace';
// Schriften liegen im Projekt (gleiches Aussehen auf dem PC und in der Cloud)
const Fonts: React.FC = () => (
  <style>{`
    @font-face{font-family:"Archivo Black";src:url(${staticFile('fonts/ArchivoBlack-Regular.ttf')})}
    @font-face{font-family:"Playfair Display";src:url(${staticFile('fonts/PlayfairDisplay-VF.ttf')});font-weight:400 900}
    @font-face{font-family:"Playfair Display";font-style:italic;src:url(${staticFile('fonts/PlayfairDisplay-Italic-VF.ttf')});font-weight:400 900}
    @font-face{font-family:"JetBrains Mono";src:url(${staticFile('fonts/JetBrainsMono-VF.ttf')});font-weight:100 800}
  `}</style>
);
const GELB = '#FFD60A', TUERKIS = '#5EEAD4', PINK = '#FF4FB8', ROT = '#FF4D5E', GRUEN = '#3DDC84', INK = '#14081F', LILA = '#7C3AED';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
// Jedes Video anders (Nico 08.12.): Farbwelt, Hook, Uebergang, Chat-Optik, Muster werden pro Video gewuerfelt
type Pal = {bg: string; blobs: string[]; a1: string; a2: string; a3: string};
const PALETTEN: Record<string, Pal> = {
  sunset: {bg: 'linear-gradient(165deg, #6D28D9 0%, #C026D3 48%, #F97316 100%)', blobs: ['#22D3EE', '#FDE047', '#FB7185'], a1: '#FFD60A', a2: '#FF4FB8', a3: '#5EEAD4'},
  ocean: {bg: 'linear-gradient(160deg, #0EA5E9 0%, #6366F1 50%, #A855F7 100%)', blobs: ['#34D399', '#F0ABFC', '#FDE047'], a1: '#FDE047', a2: '#F472B6', a3: '#34D399'},
  lime: {bg: 'linear-gradient(165deg, #059669 0%, #65A30D 50%, #EAB308 100%)', blobs: ['#22D3EE', '#F472B6', '#FEF08A'], a1: '#FFFFFF', a2: '#F472B6', a3: '#22D3EE'},
  neon: {bg: 'linear-gradient(170deg, #1E0B3A 0%, #3B0764 50%, #0F172A 100%)', blobs: ['#F0F', '#0FF', '#FF3D7F'], a1: '#39FF14', a2: '#FF2BD6', a3: '#00F0FF'},
  candy: {bg: 'linear-gradient(160deg, #EC4899 0%, #FB923C 52%, #FACC15 100%)', blobs: ['#A78BFA', '#38BDF8', '#F87171'], a1: '#FFFFFF', a2: '#7C3AED', a3: '#38BDF8'},
};
let P: Pal = PALETTEN.sunset;
let ST = {hook: 'stapel', uebergang: 'wischer', chat: 'dunkel', muster: 'gitter'};
const TEXTE = {
  en: {before: 'BEFORE', after: 'AFTER', chat: 'AI CHAT', kopier: 'COPY THIS PROMPT ↓', mitTrick: 'WITH THE TRICK', normal: 'NORMAL PROMPT', kommentar: 'COMMENT A OR B 👇', echt: 'real answer · free AI model'},
  de: {before: 'VORHER', after: 'NACHHER', chat: 'KI-CHAT', kopier: 'PROMPT KOPIEREN ↓', mitTrick: 'MIT DEM TRICK', normal: 'NORMALER PROMPT', kommentar: 'KOMMENTIER A ODER B 👇', echt: 'echte Antwort · kostenloses KI-Modell'},
};
let L = TEXTE.en;
const outE = Easing.bezier(0.16, 1, 0.3, 1);
const back = Easing.out(Easing.back(1.7));

// ---------------------------------------------------------------- Hintergrund (hell, bewegt)
const Bg: React.FC<{t: number; puls: number; phase: number}> = ({t, puls, phase}) => {
  const blob = (cx: number, cy: number, r: number, c: string, sp: number, ph: number) => {
    const x = cx + Math.sin(t * sp + ph) * 130, y = cy + Math.cos(t * sp * 0.8 + ph) * 170;
    return <div style={{position: 'absolute', left: x - r, top: y - r, width: 2 * r, height: 2 * r, borderRadius: '50%', background: c, filter: 'blur(90px)', opacity: 0.85}} />;
  };
  return (
    <AbsoluteFill style={{background: P.bg, overflow: 'hidden',
      filter: `hue-rotate(${phase}deg) brightness(${1 + puls * 0.25}) saturate(${1 + puls * 0.3})`, transform: `scale(${1.04 + puls * 0.04 + Math.sin(t * 0.25) * 0.02}) rotate(${Math.sin(t * 0.2) * 1.2}deg)`}}>
      {blob(200, 300, 380, P.blobs[0], 0.35, 0)}
      {blob(900, 950, 420, P.blobs[1], 0.28, 2)}
      {blob(300, 1650, 460, P.blobs[2], 0.31, 4)}
      <AbsoluteFill style={{backgroundImage: ST.muster === 'punkte' ? 'radial-gradient(rgba(255,255,255,0.18) 3px, transparent 4px)'
        : ST.muster === 'streifen' ? 'repeating-linear-gradient(45deg, rgba(255,255,255,0.07) 0 22px, transparent 22px 60px)'
        : ST.muster === 'kreise' ? 'repeating-radial-gradient(circle at 50% 45%, rgba(255,255,255,0.07) 0 3px, transparent 3px 70px)'
        : 'linear-gradient(rgba(255,255,255,0.08) 2px, transparent 2px), linear-gradient(90deg, rgba(255,255,255,0.08) 2px, transparent 2px)',
        backgroundSize: '60px 60px', backgroundPosition: `${(t * 12) % 60}px ${(t * 45) % 60}px`, opacity: 0.8 + puls * 0.6}} />
      {puls > 0.02 ? <div style={{position: 'absolute', left: 540 - (1 - puls) * 900, top: 860 - (1 - puls) * 900, width: (1 - puls) * 1800, height: (1 - puls) * 1800,
        borderRadius: '50%', border: `${10 + puls * 30}px solid rgba(255,255,255,${puls * 0.35})`}} /> : null}
      {Array.from({length: 18}).map((_, i) => {
        const x = (i * 263) % 1080, y = 1920 - ((t * (40 + (i % 5) * 18) + i * 157) % 2100);
        return <div key={i} style={{position: 'absolute', left: x, top: y, width: 10 + (i % 3) * 6, height: 10 + (i % 3) * 6,
          background: ['#fff', P.a1, P.a3, P.a2][i % 4], opacity: 0.55, transform: `rotate(${t * 40 + i * 20}deg)`}} />;
      })}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- Roboter (eigene Figur des Kanals)
const Robo: React.FC<{t: number; s: number; e: number; stimmung?: TBeat['robo']; spricht: boolean; x?: number; y?: number; gr?: number}> = ({t, s, e, stimmung = 'froh', spricht, x = 70, y = 1190, gr = 230}) => {
  const lt = t - s;
  const ein = interpolate(lt, [0, 0.3], [0, 1], {...clamp, easing: back});
  const aus = interpolate(t, [e - 0.2, e], [1, 0], clamp);
  if (lt < 0 || t > e) return null;
  const schweb = Math.sin(t * 3) * 10;
  const blinz = (Math.floor(t * 10) % 37) === 0 ? 0.15 : 1;
  const mund = spricht ? 8 + Math.abs(Math.sin(t * 22)) * 26 : 8;
  const augenY = stimmung === 'meh' ? 4 : 0;
  return (
    <div style={{position: 'absolute', left: x, top: y + schweb + (1 - ein) * 300, width: gr, height: gr * 1.1, opacity: aus, transform: `rotate(${Math.sin(t * 2) * 4}deg) scale(${ein})`}}>
      <svg viewBox="0 0 200 220" width={gr} height={gr * 1.1}>
        <line x1="100" y1="30" x2="100" y2="8" stroke={INK} strokeWidth="8" />
        <circle cx="100" cy="10" r="12" fill={PINK} stroke={INK} strokeWidth="5" />
        <rect x="10" y="30" width="180" height="150" rx="38" fill={TUERKIS} stroke={INK} strokeWidth="10" />
        <rect x="34" y="54" width="132" height="100" rx="24" fill={INK} />
        {stimmung === 'wow' ? <>
          <text x="68" y="108" fontSize="44" textAnchor="middle" fill={GELB}>★</text><text x="132" y="108" fontSize="44" textAnchor="middle" fill={GELB}>★</text>
        </> : <>
          <rect x="56" y={84 + augenY} width="22" height={26 * blinz} rx="8" fill={TUERKIS} />
          <rect x="122" y={84 + augenY} width="22" height={26 * blinz} rx="8" fill={TUERKIS} />
        </>}
        {stimmung === 'meh'
          ? <rect x="78" y="128" width="44" height="8" rx="4" fill={TUERKIS} />
          : <rect x={100 - 20} y={124} width="40" height={Math.min(mund, 24)} rx="10" fill={PINK} />}
        <rect x="60" y="182" width="80" height="30" rx="10" fill={PINK} stroke={INK} strokeWidth="8" />
      </svg>
    </div>
  );
};

// ---------------------------------------------------------------- Sticker-Titel (Papier + gelbes Klebeband)
const Sticker: React.FC<{zeilen: string[]; lt: number}> = ({zeilen, lt}) => {
  const p = interpolate(lt, [0, 0.28], [0, 1], {...clamp, easing: back});
  return (
    <div style={{position: 'absolute', left: 50, width: 860, top: 110, transform: `translateY(${(1 - p) * -260}px) rotate(${-1.5 + (1 - p) * -6}deg)`}}>
      <div style={{background: '#FFF8EC', padding: '18px 28px 16px', boxShadow: `8px 8px 0 ${INK}`, textAlign: 'center'}}>
        <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 64, color: INK, lineHeight: 1.02, textTransform: 'uppercase'}}>{zeilen[0]}</div>
        {zeilen[1] ? <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 52, color: LILA, lineHeight: 1.05, textTransform: 'uppercase'}}>{zeilen[1]}</div> : null}
      </div>
      <div style={{position: 'absolute', left: -24, top: -16, width: 150, height: 44, background: 'rgba(253,224,71,0.9)', transform: 'rotate(-14deg)'}} />
      <div style={{position: 'absolute', right: -20, top: -12, width: 150, height: 44, background: 'rgba(253,224,71,0.9)', transform: 'rotate(12deg)'}} />
    </div>
  );
};

// ---------------------------------------------------------------- Knall-Woerter (Hook / Wortwand)
const fit = (s: string, max: number, breite = 960) => Math.min(max, Math.floor(breite / (Math.max(1, s.length) * 0.74)));
// Icon zum gesprochenen Wort: Pop mit Ueberschwingen, leichtes Wackeln/Schweben, Funken-Ring (Nico 12.12.)
const SymbolKarte: React.FC<{icon: string; wort?: string; lt: number}> = ({icon, wort, lt}) => {
  const pop = interpolate(lt, [0, 0.13, 0.3], [0.2, 1.2, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const r = interpolate(lt, [0.05, 0.65], [120, 330], clamp), fo = interpolate(lt, [0.05, 0.65], [1, 0], clamp);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 380, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
      <div style={{position: 'relative', width: 420, height: 420}}>
        {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => <div key={i} style={{position: 'absolute', left: 210 + Math.cos(i * 0.785) * r - 12, top: 210 + Math.sin(i * 0.785) * r - 12,
          width: 24, height: 24, borderRadius: 12, background: i % 2 ? P.a1 : P.a2, opacity: fo}} />)}
        <div style={{position: 'absolute', inset: 0, borderRadius: 110, background: 'rgba(255,255,255,0.12)', border: `4px solid ${P.a1}`,
          display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: '"Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji", sans-serif', fontSize: 240,
          transform: `translateY(${Math.sin(lt * 2.4) * 12}px) rotate(${Math.sin(lt * 5) * 5}deg) scale(${pop})`}}>{icon}</div>
      </div>
      {wort ? <div style={{marginTop: 50, fontFamily: FONT, fontSize: fit(wort, 110, 900), color: '#FFFFFF', textTransform: 'uppercase',
        opacity: interpolate(lt, [0.15, 0.35], [0, 1], clamp), transform: `translateY(${interpolate(lt, [0.15, 0.35], [40, 0], clamp)}px)`}}>{wort}</div> : null}
    </div>
  );
};

// Punch-in: schneller Zoom (Ueberschwingen) auf das Detail, danach langsames Nachziehen
const zoomStil = (x: TBeat | null, t: number): React.CSSProperties | undefined => {
  if (!x || !x.zoom) return undefined;
  const lt = t - x.s, k = x.zoom.k;
  const s = interpolate(lt, [0, 0.12, 0.24], [1, k * 1.06, k], {...clamp, easing: Easing.out(Easing.cubic)}) * (1 + 0.02 * Math.min(1, lt / Math.max(0.5, x.e - x.s)));
  return {transform: `scale(${s})`, transformOrigin: `${x.zoom.x}% ${x.zoom.y}%`};
};
const basisVon = (x: TBeat | null): TBeat | null => (x && x.basis_s != null ? {...x, s: x.basis_s, e: x.basis_e ?? x.e} : x);

const Knallwand: React.FC<{worte: string[]; lt: number; top?: number}> = ({worte, lt, top = 470}) => (
  <div style={{position: 'absolute', left: 30, right: 30, top, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
    {worte.map((w, i) => {
      const p = interpolate(lt, [i * 0.2, i * 0.2 + 0.14], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
      const farbe = i === worte.length - 1 ? P.a1 : i === 1 ? P.a2 : '#FFFFFF';
      return <div key={i} style={{fontFamily: FONT, fontWeight: 900, fontSize: fit(w, w.length > 10 ? 130 : 175, 940), lineHeight: 1.0, textTransform: 'uppercase', color: farbe,
        opacity: p, transform: `scale(${2.6 - 1.6 * p}) rotate(${(1 - p) * (i % 2 ? 10 : -10) + (i % 2 ? 1.5 : -1.5)}deg)`, filter: `blur(${(1 - p) * 8}px)`,
        WebkitTextStroke: `18px ${INK}`, paintOrder: 'stroke fill', textAlign: 'center'}}>{w}</div>;
    })}
  </div>
);

// Hook-Varianten: Stapel (Knallwand), Zoom (ein Wort nach dem anderen riesig), Split (Zeilen von links/rechts), Tippen (riesige Chat-Blase)
const HookZoom: React.FC<{worte: string[]; lt: number}> = ({worte, lt}) => {
  const alle = worte.join(' ').split(/\s+/).filter(Boolean);
  const proWort = 0.32, i = Math.min(alle.length - 1, Math.floor(lt / proWort)), ende = lt > alle.length * proWort;
  if (ende) return <Knallwand worte={worte} lt={10} top={330} />;
  const k = interpolate(lt - i * proWort, [0, 0.16], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 640, textAlign: 'center', fontFamily: FONT, fontSize: fit(alle[i], alle[i].length > 7 ? 190 : 260, 980), color: i === alle.length - 1 ? P.a1 : '#fff',
      transform: `scale(${2.2 - 1.2 * k}) rotate(${(i % 2 ? 4 : -4) * (1 - k)}deg)`, opacity: k, WebkitTextStroke: `20px ${INK}`, paintOrder: 'stroke fill', textTransform: 'uppercase'}}>{alle[i]}</div>
  );
};
const HookSplit: React.FC<{worte: string[]; lt: number}> = ({worte, lt}) => (
  <div style={{position: 'absolute', left: 0, right: 0, top: 360, display: 'flex', flexDirection: 'column', gap: 10}}>
    {worte.map((w, i) => {
      const k = interpolate(lt, [i * 0.18, i * 0.18 + 0.22], [0, 1], {...clamp, easing: outE});
      return <div key={i} style={{alignSelf: 'center', background: i === worte.length - 1 ? P.a1 : i % 2 ? P.a2 : '#fff', color: INK, fontFamily: FONT, fontSize: fit(w, 120, 880),
        padding: '6px 34px', borderRadius: 18, boxShadow: `10px 10px 0 ${INK}`, textTransform: 'uppercase', transform: `translateX(${(1 - k) * (i % 2 ? 1300 : -1300)}px) rotate(${i % 2 ? 2 : -2}deg)`}}>{w}</div>;
    })}
  </div>
);
const HookTippen: React.FC<{worte: string[]; lt: number}> = ({worte, lt}) => {
  const txt = worte.join(' '), n = Math.round(interpolate(lt, [0.05, 0.9], [0, txt.length], clamp));
  const k = interpolate(lt, [0, 0.25], [0, 1], {...clamp, easing: back});
  return (
    <div style={{position: 'absolute', left: 70, right: 70, top: 420, transform: `scale(${k})`}}>
      <div style={{background: '#fff', color: INK, fontFamily: FONT, fontSize: 104, lineHeight: 1.05, padding: '34px 40px', borderRadius: '48px 48px 48px 10px',
        boxShadow: `14px 14px 0 ${INK}`, textTransform: 'uppercase'}}>{txt.slice(0, n)}<span style={{color: P.a2, opacity: Math.sin(lt * 14) > 0 ? 1 : 0}}>▌</span></div>
    </div>
  );
};
const Hook: React.FC<{worte: string[]; lt: number}> = ({worte, lt}) =>
  ST.hook === 'zoom' ? <HookZoom worte={worte} lt={lt} /> : ST.hook === 'split' ? <HookSplit worte={worte} lt={lt} /> :
  ST.hook === 'tippen' ? <HookTippen worte={worte} lt={lt} /> : <Knallwand worte={worte} lt={lt} top={330} />;

// ---------------------------------------------------------------- Serien-Pille oben (Vorbild: 'Chat GPT Codes pt.5')
const Serie: React.FC<{text: string; lt: number}> = ({text, lt}) => {
  const k = interpolate(lt, [0.05, 0.3], [0, 1], {...clamp, easing: back});
  return (
    <div style={{position: 'absolute', top: 120, width: '100%', display: 'flex', justifyContent: 'center', transform: `scale(${k})`, opacity: k}}>
      <div style={{background: '#fff', color: INK, fontFamily: FONT, fontWeight: 900, fontSize: 58, padding: '12px 36px', borderRadius: 44,
        boxShadow: '8px 10px 0 rgba(20,8,31,0.55)'}}>{text}</div>
    </div>
  );
};

// ---------------------------------------------------------------- Chat-Karte: Prompt wird getippt, echte Antwort laeuft ein
const Chat: React.FC<{b: TBeat; t: number; prompt: string; antwort: string}> = ({b, t, prompt, antwort}) => {
  const lt = t - b.s, d = b.e - b.s;
  const ein = interpolate(lt, [0, 0.3], [0, 1], {...clamp, easing: back});
  const tippEnde = Math.min(1.2, d * 0.4);
  const n = Math.round(interpolate(lt, [0.25, tippEnde], [0, prompt.length], clamp));
  const ws = antwort.split(' ');
  const m = Math.round(interpolate(lt, [tippEnde + 0.25, Math.max(tippEnde + 0.6, d - 0.3)], [0, ws.length], clamp));
  const gut = b.seite === 'gut';
  const etikett = gut ? L.after : L.before;
  const term = ST.chat === 'terminal', hell = ST.chat === 'hell';
  const kartenBg = term ? '#05080A' : hell ? '#FFFFFF' : INK;
  const kopfFarbe = term ? '#3DDC84' : hell ? '#6B6580' : '#B9B3C9';
  const frageBg = term ? 'transparent' : gut ? `linear-gradient(135deg, ${LILA}, ${P.a2})` : hell ? '#EDEAF4' : '#4B4560';
  const frageFarbe = term ? '#3DDC84' : hell && !gut ? INK : '#fff';
  const antwortBg = term ? 'transparent' : gut ? (hell ? '#F2FFF6' : '#FFFFFF') : hell ? '#F4F2F8' : '#E4E1EC';
  const antwortFarbe = term ? '#E6FFE9' : INK;
  const neig = ST.chat === 'hell' ? (gut ? 1.2 : -1.2) : 0;
  return (
    <div style={{position: 'absolute', left: 50, width: 860, top: 330, transform: `translateY(${(1 - ein) * 500}px) scale(${0.9 + 0.1 * ein}) rotate(${neig}deg)`, opacity: ein}}>
      <div style={{background: kartenBg, borderRadius: term ? 14 : 34, padding: '26px 28px 30px', boxShadow: `0 0 0 6px ${gut ? GRUEN : ROT}, 14px 16px 0 rgba(20,8,31,0.55)`, minHeight: 620}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 22}}>
          {[ROT, GELB, GRUEN].map((c, i) => <div key={i} style={{width: 20, height: 20, borderRadius: 10, background: c}} />)}
          <span style={{marginLeft: 14, fontFamily: term ? MONO : FONT, fontSize: 26, color: kopfFarbe}}>{term ? 'ai@terminal:~$' : L.chat}</span>
          <span style={{marginLeft: 'auto', fontFamily: FONT, fontWeight: 900, fontSize: 28, color: INK, background: gut ? GRUEN : '#C9C3D8', padding: '4px 16px', borderRadius: 10}}>{etikett}</span>
        </div>
        <div style={{display: 'flex', justifyContent: term ? 'flex-start' : 'flex-end'}}>
          <div style={{maxWidth: term ? 800 : 680, background: frageBg, color: frageFarbe, fontFamily: term ? MONO : FONT, fontSize: term ? 38 : 42, lineHeight: 1.25,
            padding: term ? '4px 0' : '18px 24px', borderRadius: '26px 26px 6px 26px'}}>{term ? '> ' : ''}{prompt.slice(0, n)}{n < prompt.length ? <span style={{opacity: Math.sin(lt * 14) > 0 ? 1 : 0}}>▌</span> : null}</div>
        </div>
        {m > 0 ? (
          <div style={{display: 'flex', gap: 16, marginTop: 24}}>
            {term ? null : <div style={{width: 64, height: 64, borderRadius: 20, background: P.a3, flexShrink: 0, border: `5px solid #0B0613`}} />}
            <div style={{background: antwortBg, color: antwortFarbe, fontFamily: term ? MONO : SERIF, fontSize: term ? 40 : 46, lineHeight: 1.28, padding: term ? '4px 0' : '20px 26px',
              borderRadius: '6px 26px 26px 26px', maxWidth: 720}}>{ws.slice(0, m).join(' ')}</div>
          </div>
        ) : null}
      </div>
      <div style={{fontFamily: FONT, fontSize: 22, color: 'rgba(255,255,255,0.85)', marginTop: 12, textAlign: 'right'}}>{L.echt}</div>
    </div>
  );
};

// ---------------------------------------------------------------- Prompt-Karte zum Abschreiben
const PromptKarte: React.FC<{b: TBeat; t: number; prompt: string; trick: string}> = ({b, t, prompt, trick}) => {
  const lt = t - b.s;
  const ein = interpolate(lt, [0, 0.3], [0, 1], {...clamp, easing: back});
  const i = trick ? prompt.toLowerCase().indexOf(trick.toLowerCase()) : -1;
  const mark = interpolate(lt, [0.5, 1.1], [0, 100], clamp);
  const teil = (x: string, k: number) => <span key={k}>{x}</span>;
  return (
    <div style={{position: 'absolute', left: 60, width: 840, top: 520, transform: `rotate(${-2 + (1 - ein) * 14}deg) scale(${0.6 + 0.4 * ein})`, opacity: ein}}>
      <div style={{background: '#FFF8EC', padding: '34px 38px 40px', boxShadow: `12px 12px 0 ${INK}`}}>
        <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 48, color: LILA, marginBottom: 20}}>{L.kopier}</div>
        <div style={{fontFamily: MONO, fontWeight: 700, fontSize: prompt.length > 130 ? 54 : 50, color: INK, lineHeight: 1.34}}>
          {i >= 0 ? [teil(prompt.length > 130 && i > 50 ? prompt.slice(0, 48).replace(/\s+\S*$/, '') + ' … ' : prompt.slice(0, i), 0),
            <span key={1} style={{backgroundImage: `linear-gradient(90deg, ${P.a1 === '#FFFFFF' ? GELB : P.a1} ${mark}%, transparent ${mark}%)`, padding: '0 4px'}}>{prompt.slice(i, i + trick.length)}</span>,
            teil(prompt.slice(i + trick.length), 2)] : prompt}
        </div>
      </div>
      <div style={{position: 'absolute', left: 300, top: -22, width: 220, height: 50, background: 'rgba(253,224,71,0.9)', transform: 'rotate(-3deg)'}} />
    </div>
  );
};

// ---------------------------------------------------------------- Vorher/Nachher-Vergleich
const Vergleich: React.FC<{b: TBeat; t: number; schlecht: string; gut: string}> = ({b, t, schlecht, gut}) => {
  const lt = t - b.s;
  const k1 = interpolate(lt, [0, 0.3], [0, 1], {...clamp, easing: back});
  const k2 = interpolate(lt, [0.35, 0.65], [0, 1], {...clamp, easing: back});
  const karte = (txt: string, ok: boolean, k: number, top: number) => (
    <div style={{position: 'absolute', left: 60, width: 840, top, transform: `translateX(${(1 - k) * (ok ? 1000 : -1000)}px) rotate(${ok ? 1.5 : -1.5}deg)`,
      background: ok ? '#fff' : '#D9D5E3', borderRadius: 26, padding: '24px 28px', boxShadow: `10px 10px 0 ${INK}`, border: `6px solid ${ok ? GRUEN : '#8E879F'}`}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 14, marginBottom: 10}}>
        <span style={{fontFamily: FONT, fontWeight: 900, fontSize: 56, color: ok ? GRUEN : ROT}}>{ok ? '✓' : '✗'}</span>
        <span style={{fontFamily: FONT, fontWeight: 900, fontSize: 36, color: INK}}>{ok ? L.mitTrick : L.normal}</span>
      </div>
      <div style={{fontFamily: SERIF, fontSize: 38, color: INK, lineHeight: 1.32, opacity: ok ? 1 : 0.75}}>{txt}</div>
    </div>
  );
  const kurz = (s: string) => (s.length > 150 ? s.slice(0, 150).replace(/\s+\S*$/, '') + ' …' : s);
  return <>{karte(kurz(schlecht), false, k1, 330)}{karte(kurz(gut), true, k2, 830)}</>;
};

const Schritte: React.FC<{b: TBeat; t: number}> = ({b, t}) => {
  const lt = t - b.s;
  return (
    <div style={{position: 'absolute', left: 50, width: 860, top: 500, display: 'flex', flexDirection: 'column', gap: 40}}>
      {(b.schritte || []).slice(0, 3).map((x, i) => {
        const p = interpolate(lt, [0.1 + i * 0.35, 0.4 + i * 0.35], [0, 1], {...clamp, easing: back});
        return <div key={i} style={{display: 'flex', alignItems: 'center', gap: 26, background: '#FFF8EC', borderRadius: 24, padding: '22px 28px', boxShadow: `10px 10px 0 ${INK}`,
          transform: `translateX(${(1 - p) * (i % 2 ? 900 : -900)}px) rotate(${i % 2 ? 1 : -1}deg)`}}>
          <span style={{fontFamily: FONT, fontWeight: 900, fontSize: 72, color: '#fff', background: [P.a2, LILA, '#F97316'][i], width: 100, height: 100, borderRadius: 24,
            display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0}}>{i + 1}</span>
          <span style={{fontFamily: FONT, fontWeight: 900, fontSize: 56, color: INK, lineHeight: 1.1}}>{x}</span>
        </div>;
      })}
    </div>
  );
};

const Zahl: React.FC<{b: TBeat; t: number}> = ({b, t}) => {
  const lt = t - b.s;
  const k = interpolate(lt, [0.05, 0.8], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const raw = b.zahl || '';
  const mm = raw.match(/^(\D*)(\d[\d,.]*)(.*)$/);
  const txt = mm ? mm[1] + String(Math.round(parseFloat(mm[2].replace(/,/g, '')) * k)) + mm[3] : raw;
  const schlag = interpolate(lt, [0.8, 0.9, 1.1], [1, 1.2, 1], clamp);
  return (
    <div style={{position: 'absolute', left: 0, width: 1080, top: 540, textAlign: 'center', transform: `scale(${schlag})`}}>
      <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 280, color: GELB, lineHeight: 1, WebkitTextStroke: `18px ${INK}`, paintOrder: 'stroke fill'}}>{txt}</div>
      {b.zahlKlein ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontWeight: 900, fontSize: 80, color: '#fff', WebkitTextStroke: `10px ${INK}`, paintOrder: 'stroke fill'}}>{b.zahlKlein}</div> : null}
    </div>
  );
};

const Stempel: React.FC<{text: string; lt: number; gut: boolean}> = ({text, lt, gut}) => {
  if (lt < 0) return null;
  const p = interpolate(lt, [0, 0.12], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  return (
    <div style={{position: 'absolute', right: 70, top: 1010, transform: `scale(${2.4 - 1.4 * p}) rotate(${gut ? -8 : 10}deg)`, opacity: p}}>
      <div style={{background: gut ? GRUEN : ROT, color: '#fff', fontFamily: FONT, fontWeight: 900, fontSize: 70, padding: '6px 30px', borderRadius: 16,
        border: `7px solid ${INK}`, boxShadow: `8px 8px 0 ${INK}`, textTransform: 'uppercase'}}>{text}</div>
    </div>
  );
};

// ---------------------------------------------------------------- Untertitel (Try-AI-Stil)
const bloecke = (w: TWort[]) => {
  const out: TWort[][] = []; let cur: TWort[] = [];
  for (const x of w) {
    const len = cur.reduce((n, y) => n + y.t.length + 1, 0) + x.t.length;
    if (cur.length && (cur.length >= 3 || len > 16 || x.s - cur[cur.length - 1].e > 0.35)) {out.push(cur); cur = [];}
    cur.push(x);
    if (/[.!?,:;]$/.test(x.t)) {out.push(cur); cur = [];}
  }
  if (cur.length) out.push(cur);
  return out;
};
const Untertitel: React.FC<{woerter: TWort[]; t: number; top: number}> = ({woerter, t, top}) => {
  const bl = React.useMemo(() => bloecke(woerter), [woerter]);
  const i = bl.findIndex((b, k) => t >= b[0].s - 0.03 && t < Math.min(bl[k + 1]?.[0].s ?? 1e9, b[b.length - 1].e + 0.4));
  if (i < 0) return null;
  const b = bl[i];
  const p = interpolate(t, [b[0].s - 0.03, b[0].s + 0.12], [0, 1], {...clamp, easing: back});
  return (
    <div style={{position: 'absolute', left: 40, width: 880, top, textAlign: 'center', transform: `scale(${0.85 + 0.15 * p})`, opacity: Math.min(1, p * 2)}}>
      <span style={{fontFamily: FONT, fontWeight: 900, fontSize: 76, lineHeight: 1.1, WebkitTextStroke: `16px ${INK}`, paintOrder: 'stroke fill'}}>
        {b.map((w, k) => {
          const an = t >= w.s - 0.02;
          const pop = interpolate(t, [w.s - 0.02, w.s + 0.1], [0, 1], {...clamp, easing: back});
          return <span key={k} style={{display: 'inline-block', color: w.hl ? GELB : '#fff', opacity: an ? 1 : 0.4, transform: `scale(${an ? 0.82 + 0.18 * pop : 0.92})`,
            fontFamily: w.hl ? SERIF : FONT, fontStyle: w.hl ? 'italic' : 'normal', fontSize: w.hl ? 86 : 76, marginRight: k < b.length - 1 ? 16 : 0}}>{w.t.replace(/[*]/g, '')}</span>;
        })}
      </span>
    </div>
  );
};

const Abstimmung: React.FC<{c: NonNullable<TryProps['cta']>; t: number}> = ({c, t}) => {
  const lt = t - c.s;
  const p = (k: number) => interpolate(lt, [0.05 + k * 0.16, 0.35 + k * 0.16], [0, 1], {...clamp, easing: back});
  const karte = (txt: string, bu: string, k: number, farbe: string) => (
    <div style={{display: 'flex', alignItems: 'center', gap: 22, background: '#fff', borderRadius: 26, padding: '22px 28px', boxShadow: `10px 10px 0 ${INK}`,
      transform: `translateX(${(1 - p(k)) * (k % 2 ? 1100 : -1100)}px) rotate(${k % 2 ? 1.5 : -1.5}deg)`, width: 840}}>
      <span style={{fontFamily: FONT, fontWeight: 900, fontSize: 80, color: '#fff', background: farbe, width: 110, height: 110, borderRadius: 26, display: 'flex',
        alignItems: 'center', justifyContent: 'center', flexShrink: 0}}>{bu}</span>
      <span style={{fontFamily: FONT, fontWeight: 900, fontSize: 46, color: INK, lineHeight: 1.1}}>{txt}</span>
    </div>
  );
  return (
    <div style={{position: 'absolute', left: 60, top: 330, display: 'flex', flexDirection: 'column', gap: 34}}>
      <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 104, color: GELB, lineHeight: 1, transform: `scale(${p(0)})`, WebkitTextStroke: `16px ${INK}`, paintOrder: 'stroke fill',
        textTransform: 'uppercase', width: 900}}>{c.frage}</div>
      {karte(c.a, 'A', 1, PINK)}
      {karte(c.b, 'B', 2, LILA)}
      <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 44, color: '#fff', opacity: p(3), WebkitTextStroke: `10px ${INK}`, paintOrder: 'stroke fill'}}>{L.kommentar}</div>
    </div>
  );
};

// ---------------------------------------------------------------- Wischer zwischen Beats (deckt den Schnitt, wirkt wie eine Kamerabewegung)
const Wischer: React.FC<{beats: TBeat[]; t: number}> = ({beats, t}) => {
  const n = beats.find((b, i) => i > 0 && Math.abs(t - b.s) < 0.2);
  if (!n) return null;
  const k = interpolate(t, [n.s - 0.2, n.s + 0.2], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const farben = [P.a1, P.a2, P.a3, '#fff'];
  const i = beats.indexOf(n) % farben.length;
  if (ST.uebergang === 'zoom') return <AbsoluteFill style={{background: '#fff', opacity: interpolate(Math.abs(t - n.s), [0, 0.12], [0.55, 0], clamp), pointerEvents: 'none'}} />;
  if (ST.uebergang === 'flip') return null;
  if (ST.uebergang === 'pixel') {
    const kk = 1 - Math.abs(t - n.s) / 0.2;
    return (
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        {Array.from({length: 8 * 14}).map((_, j) => {
          const x = j % 8, y = Math.floor(j / 8), an = ((x * 7 + y * 13) % 10) / 10 < kk;
          return an ? <div key={j} style={{position: 'absolute', left: x * 135, top: y * 137, width: 136, height: 138, background: farben[(x + y) % 4]}} /> : null;
        })}
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{pointerEvents: 'none', overflow: 'hidden'}}>
      {[0, 1].map((j) => (
        <div key={j} style={{position: 'absolute', left: -600 + (k - j * 0.12) * 2600, top: -300, width: 260 - j * 120, height: 2600, background: j ? farben[(i + 1) % 4] : farben[i],
          transform: 'rotate(18deg)', opacity: 0.95, boxShadow: `0 0 0 8px ${INK}`}} />
      ))}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- Komposition
export const TryTricks: React.FC<TryProps> = (p) => {
  P = PALETTEN[p.stil?.palette || 'sunset'] || PALETTEN.sunset;
  L = p.sprache === 'de' ? TEXTE.de : TEXTE.en;
  ST = {hook: p.stil?.hook || 'stapel', uebergang: p.stil?.uebergang || 'wischer', chat: p.stil?.chat || 'dunkel', muster: p.stil?.muster || 'gitter'};
  const f = useCurrentFrame(), {fps} = useVideoConfig();
  const t = f / fps;
  const idx = p.beats.findIndex((b) => t >= b.s && t < b.e);
  const b = idx >= 0 ? p.beats[idx] : null;
  const ctaAn = !!(p.cta && t >= p.cta.s);
  const stoss = (p.shakes || []).reduce((a, s) => {const d = t - s; return d >= 0 && d < 0.28 ? Math.max(a, (1 - d / 0.28) * 20) : a;}, 0);
  const spricht = React.useMemo(() => {
    const n = Math.ceil(p.dauer * fps) + 2, a = new Array(n).fill(false);
    for (const w of p.woerter) for (let k = Math.floor((w.s - 0.05) * fps); k <= Math.ceil((w.e + 0.1) * fps); k++) if (k >= 0 && k < n) a[k] = true;
    return a;
  }, [p.woerter, p.dauer, fps]);
  // Sticker bleibt fuer seinen Abschnitt stehen (wechselt mit dem naechsten Sticker)
  const stickerBeat = [...p.beats].reverse().find((x) => x.sticker && x.sticker.length && t >= x.s);
  const musikVol = (fr: number) => {
    const tt = fr / fps;
    const basis = spricht[fr] ? 0.1 : 0.22;
    const start = tt < 4 ? 0.6 : 1;
    const stille = p.cta ? interpolate(tt, [p.cta.s - 0.6, p.cta.s - 0.3, p.cta.s, p.cta.s + 0.1], [1, 0, 0, 1.3], clamp) : 1;
    const ende = interpolate(tt, [p.dauer - 1.2, p.dauer], [1, 0], clamp);
    return Math.min(0.26, basis * start * stille * ende);
  };
  const hl = (lt: number) => interpolate(lt, [0, 0.22], [0, 1], {...clamp, easing: outE});
  const puls = (p.shakes || []).reduce((m, s) => {const d = t - s; return d >= 0 && d < 0.4 ? Math.max(m, 1 - d / 0.4) : m;}, 0);
  const phase = interpolate(t, p.beats.map((x) => x.s).concat([Math.max(p.dauer, p.beats[p.beats.length - 1].s + 0.01)]), p.beats.map((_, i) => (i % 4) * 22 - 20).concat([((p.beats.length) % 4) * 22 - 20]), clamp);
  // Folgestueck derselben Szene (Punch-in): kein Wisch-Uebergang, die Szene laeuft weiter und springt nur naeher ran
  const weiter = !!(b && b.basis_s != null && b.s > b.basis_s + 0.01);
  const vorher = idx > 0 && t - p.beats[idx].s < 0.3 && !weiter ? p.beats[idx - 1] : null;
  const rausK = vorher ? interpolate(t - p.beats[idx].s, [0, 0.3], [0, 1], {...clamp, easing: Easing.in(Easing.cubic)}) : 1;
  const reinK = b ? interpolate(t - b.s, [0, 0.3], [0, 1], {...clamp, easing: outE}) : 1;
  const inhalt = (x: TBeat) => (
    x.art === 'hook' ? <><AbsoluteFill style={{background: 'radial-gradient(circle at 50% 30%, rgba(12,4,24,0.55), rgba(12,4,24,0.25) 70%)'}} /><Hook worte={p.hook} lt={t - x.s + 0.15} /></> :
    x.art === 'wort' ? <Knallwand worte={x.worte || []} lt={t - x.s} /> :
    x.art === 'chat' ? <Chat b={x} t={t} prompt={x.seite === 'gut' ? p.promptGut : p.promptSchlecht} antwort={x.seite === 'gut' ? p.antwortGut : p.antwortSchlecht} /> :
    x.art === 'prompt' ? <PromptKarte b={x} t={t} prompt={p.promptGut} trick={p.trick} /> :
    x.art === 'vergleich' ? <Vergleich b={x} t={t} schlecht={p.antwortSchlecht} gut={p.antwortGut} /> :
    x.art === 'schritte' ? <Schritte b={x} t={t} /> :
    x.art === 'zahl' ? <Zahl b={x} t={t} /> :
    x.art === 'symbol' ? <SymbolKarte icon={x.icon || '✨'} wort={x.wort} lt={t - x.s} /> : null);
  const untenTop = 1345;
  return (
    <AbsoluteFill style={{background: LILA}}>
      <Fonts />
      <Bg t={t} puls={puls} phase={phase} />
      <AbsoluteFill style={{transform: `translate(${stoss * Math.sin(t * 95)}px, ${stoss * Math.cos(t * 77) * 0.7}px)`}}>
        {!ctaAn && stickerBeat && b && b.art !== 'hook' && b.art !== 'wort' ? <Sticker zeilen={stickerBeat.sticker!} lt={t - stickerBeat.s} /> : null}
        {!ctaAn && vorher ? (
          <AbsoluteFill style={{transform: ST.uebergang === 'zoom' ? `scale(${1 + rausK * 0.8})` : ST.uebergang === 'flip' ? `perspective(1600px) rotateY(${rausK * 90}deg)`
            : ST.uebergang === 'pixel' ? `translateY(${-rausK * 400}px)` : `translateX(${-rausK * 1200}px) rotate(${-rausK * 8}deg) scale(${1 - rausK * 0.15})`,
            filter: `blur(${rausK * 14}px)`, opacity: 1 - rausK * (ST.uebergang === 'flip' ? 1 : 0.6)}}>
            <AbsoluteFill style={zoomStil(vorher, t)}>{inhalt(basisVon(vorher)!)}</AbsoluteFill>
          </AbsoluteFill>
        ) : null}
        {!ctaAn && b ? (
          <AbsoluteFill style={{opacity: hl(t - b.s) > 0 ? 1 : 0, transform: !vorher ? undefined : ST.uebergang === 'zoom' ? `scale(${0.6 + 0.4 * reinK})`
            : ST.uebergang === 'flip' ? `perspective(1600px) rotateY(${(reinK - 1) * 90}deg)` : ST.uebergang === 'pixel' ? `translateY(${(1 - reinK) * 400}px)`
            : `translateX(${(1 - reinK) * 1200}px) rotate(${(1 - reinK) * 8}deg)`,
            filter: vorher && reinK < 1 ? `blur(${(1 - reinK) * 12}px)` : undefined}}>
            <AbsoluteFill style={{transform: `scale(${1 + 0.05 * Math.min(1, Math.max(0, (t - b.s) / Math.max(b.e - b.s, 0.5)))})`,
              filter: t - b.s < 0.13 ? `drop-shadow(${9 - (t - b.s) * 60}px 0 0 rgba(255,0,90,0.75)) drop-shadow(${-9 + (t - b.s) * 60}px 0 0 rgba(0,235,255,0.75))` : undefined}}>
              <AbsoluteFill style={zoomStil(b, t)}>{inhalt(basisVon(b)!)}</AbsoluteFill>
            </AbsoluteFill>
            {b.art === 'hook' && p.serie ? <Serie text={p.serie} lt={t - b.s} /> : null}
            {b.stempel ? <Stempel text={b.stempel} lt={t - b.s - Math.min(b.e - b.s - 0.6, 1.4)} gut={b.seite === 'gut'} /> : null}
          </AbsoluteFill>
        ) : null}
        {!ctaAn && b && b.robo ? <Robo t={t} s={b.s} e={b.e} stimmung={b.robo} spricht={spricht[f]} x={b.art === 'hook' ? 400 : 50} y={b.art === 'hook' ? 1010 : 1150} gr={b.art === 'hook' ? 280 : 160} /> : null}
        {ctaAn ? <Abstimmung c={p.cta!} t={t} /> : null}
        {ctaAn ? <Robo t={t} s={p.cta!.s + 0.5} e={p.dauer} stimmung="froh" spricht={spricht[f]} x={760} y={1110} gr={200} /> : null}
      </AbsoluteFill>
      {!ctaAn ? <Wischer beats={p.beats.filter((x) => !(x.basis_s != null && x.s > x.basis_s + 0.01 && x.zoom))} t={t} /> : null}
      {b && b.art !== 'wort' && !(b.art === 'hook' && t - b.s < 1.2) ? <Untertitel woerter={p.woerter} t={t} top={untenTop} /> : null}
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
