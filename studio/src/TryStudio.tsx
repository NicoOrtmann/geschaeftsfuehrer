// TryStudio: Szenen-Baukasten statt Vorlage (Nico 08.12.). Ein Kreativ-Direktor (FreeLLM) waehlt Format, Theme, Tracker
// und pro Satz eine Szene; diese Datei rendert jede Kombination. Vorbilder: Editorial-Karussell (creme, Karten, Textmarker),
// Day-Sprint-Zeitleiste, F1-Ampeln, Socratic-Dialog zweier Maskottchen, Kinetic-Canvas mit gestrichelten Feldern, Glas-OS.
import React from 'react';
import {AbsoluteFill, Audio, Easing, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Cover, CoverProps, KeywordCta, KwCta, LOOKS, setzen, LookCaptions, LookDeko, LookFonts, LookGrund} from './Look';
import {wortgruppe} from './woerter';

type Wort = {s: number; e: number; t: string; hl?: boolean};
type Szene = {s: number; e: number; art: string; tag?: string; schritt?: number; [k: string]: any};
type Cta = {s: number; frage: string; a: string; b: string} | null;
type Ton = {t: number; f: string; v: number};
export type StudioProps = {
  audio: string; musik?: string | null; dauer: number; woerter: Wort[]; szenen: Szene[]; sfx: Ton[]; cta: Cta;
  theme?: string; tracker?: {art: string; labels?: string[]} | null; serie?: string; sprache?: string;
  look?: string | null; cover?: CoverProps | null; kw?: KwCta;   // S3
};

type Th = {bg: string; bg2: string; ink: string; mute: string; karte: string; rand: string; a1: string; a2: string; ok: string; bad: string; dunkel: boolean; glow: string};
const THEMES: Record<string, Th> = {
  creme: {bg: '#F6F3EC', bg2: '#EFEAE0', ink: '#141414', mute: '#77706A', karte: '#FFFFFF', rand: 'rgba(20,20,20,0.10)', a1: '#D97746', a2: '#FFD84D', ok: '#1FA463', bad: '#E5484D', dunkel: false, glow: 'rgba(217,119,70,0.18)'},
  oled: {bg: '#050507', bg2: '#0D0D14', ink: '#F5F5F7', mute: '#8E8E99', karte: 'rgba(255,255,255,0.06)', rand: 'rgba(255,255,255,0.14)', a1: '#7CF0C8', a2: '#B48CFF', ok: '#30D158', bad: '#FF453A', dunkel: true, glow: 'rgba(124,240,200,0.20)'},
  slate: {bg: '#12161A', bg2: '#0B0E11', ink: '#FFFFFF', mute: '#8B9CA7', karte: '#1C2329', rand: 'rgba(255,255,255,0.10)', a1: '#2EE8B6', a2: '#FFA73B', ok: '#2EE8B6', bad: '#FF5C5C', dunkel: true, glow: 'rgba(46,232,182,0.16)'},
  papier: {bg: '#FBF7EF', bg2: '#F1E9DA', ink: '#1B1A17', mute: '#7A6F60', karte: '#FFFDF8', rand: 'rgba(27,26,23,0.12)', a1: '#2F5BEA', a2: '#FFE066', ok: '#16A34A', bad: '#DC2626', dunkel: false, glow: 'rgba(47,91,234,0.14)'},
};
let T: Th = THEMES.creme;
const SANS = '"Inter", system-ui, sans-serif', MONO = '"JetBrains Mono", monospace';
const KOPF_STANDARD = '"Archivo Black", "Inter", sans-serif';
let KOPF = KOPF_STANDARD;   // S3: Look setzt die Kopfschrift
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const outE = Easing.out(Easing.cubic);
const fit = (s: string, max: number, breite = 960, r = 0.6) => Math.min(max, Math.floor(breite / (Math.max(1, s.length) * r)));
const kurz = (s: string, n: number) => {const r = (s || '').replace(/[*#_`>]+/g, '').replace(/\s+/g, ' ').trim(); return r.slice(0, n) + (r.length > n ? ' …' : '');};

const Fonts: React.FC = () => (
  <style>{`
    @font-face{font-family:"Inter";src:url(${staticFile('fonts/inter-latin-wght-normal.woff2')}) format("woff2");font-weight:100 900}
    @font-face{font-family:"Inter";src:url(${staticFile('fonts/inter-latin-ext-wght-normal.woff2')}) format("woff2");font-weight:100 900;unicode-range:U+0100-024F}
    @font-face{font-family:"Archivo Black";src:url(${staticFile('fonts/ArchivoBlack-Regular.ttf')})}
    @font-face{font-family:"JetBrains Mono";src:url(${staticFile('fonts/JetBrainsMono-VF.ttf')});font-weight:100 800}
  `}</style>
);

const useSpring = (lt: number, verz = 0) => {
  const {fps} = useVideoConfig();
  return spring({frame: Math.max(0, Math.round((lt - verz) * fps)), fps, config: {damping: 14, stiffness: 140, mass: 0.7}});
};

// ---------------------------------------------------------------- Hintergrund: ruhig, hochwertig, langsam atmend
const Grund: React.FC<{t: number}> = ({t}) => (
  <AbsoluteFill style={{background: T.bg}}>
    <AbsoluteFill style={{background: `radial-gradient(circle at ${50 + Math.sin(t * 0.3) * 18}% ${30 + Math.cos(t * 0.25) * 10}%, ${T.glow}, transparent 55%)`}} />
    <AbsoluteFill style={{backgroundImage: `radial-gradient(${T.dunkel ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.05)'} 1.5px, transparent 1.5px)`, backgroundSize: '36px 36px', opacity: 0.8}} />
  </AbsoluteFill>
);

const Karte: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <div style={{background: T.karte, border: `2px solid ${T.rand}`, borderRadius: 34, boxShadow: T.dunkel ? `0 30px 80px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.08)` : '0 24px 60px rgba(20,20,20,0.12)',
    backdropFilter: T.dunkel ? 'blur(18px)' : undefined, ...style}}>{children}</div>
);

const Fenster: React.FC<{titel: string; children: React.ReactNode; rand?: string}> = ({titel, children, rand}) => (
  <Karte style={{overflow: 'hidden', border: rand ? `3px solid ${rand}` : `2px solid ${T.rand}`}}>
    <div style={{display: 'flex', alignItems: 'center', gap: 12, padding: '22px 28px', borderBottom: `2px solid ${T.rand}`}}>
      {['#FF5F57', '#FEBC2E', '#28C840'].map((c) => <div key={c} style={{width: 18, height: 18, borderRadius: 9, background: c}} />)}
      <span style={{marginLeft: 16, fontFamily: MONO, fontSize: 26, color: T.mute}}>{titel}</span>
    </div>
    <div style={{padding: '30px 34px 36px'}}>{children}</div>
  </Karte>
);

// ---------------------------------------------------------------- Szenen
// Icon zum gesprochenen Wort im Kanal-Look: Kachel mit Pop, Schweben, Funken-Ring (Nico 12.12.)
const Symbol: React.FC<{z: Szene; lt: number}> = ({z, lt}) => {
  const pop = interpolate(lt, [0, 0.13, 0.3], [0.2, 1.18, 1], {...clamp, easing: outE});
  const r = interpolate(lt, [0.05, 0.65], [110, 300], clamp), fo = interpolate(lt, [0.05, 0.65], [1, 0], clamp);
  const w = String(z.wort || '');
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 400, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
      <div style={{position: 'relative', width: 380, height: 380}}>
        {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => <div key={i} style={{position: 'absolute', left: 190 + Math.cos(i * 0.785) * r - 11, top: 190 + Math.sin(i * 0.785) * r - 11,
          width: 22, height: 22, borderRadius: 11, background: i % 2 ? T.a1 : T.a2, opacity: fo}} />)}
        <div style={{position: 'absolute', inset: 0, borderRadius: 96, background: T.karte, border: `3px solid ${T.rand}`, boxShadow: `0 30px 80px ${T.glow}`,
          display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: '"Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji", sans-serif', fontSize: 210,
          transform: `translateY(${Math.sin(lt * 2.4) * 10}px) rotate(${Math.sin(lt * 5) * 4}deg) scale(${pop})`}}>{String(z.icon || '✨')}</div>
      </div>
      {w ? <div style={{marginTop: 46, fontFamily: KOPF, fontSize: fit(w, 92, 960, 0.82), color: T.ink,
        opacity: interpolate(lt, [0.15, 0.35], [0, 1], clamp), transform: `translateY(${interpolate(lt, [0.15, 0.35], [30, 0], clamp)}px)`}}>{w}</div> : null}
    </div>
  );
};

// Nico 12.12.: Szenenwechsel muessen sichtbar sein (hell auf hell wurde weder vom Zuschauer noch von der Messung als Schnitt
// erkannt). Jede neue Szene: schneller diagonaler Farbwisch in den Kanalfarben, Richtung wechselt. Punch-ins haben ihren Blitz.
const Wisch: React.FC<{lt: number; i: number}> = ({lt, i}) => {
  if (lt < 0 || lt > 0.3) return null;
  const k = interpolate(lt, [0, 0.3], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const r = i % 2 ? -1 : 1;
  // Flaeche 130 % breit zieht einmal ganz durchs Bild (in der Mitte deckt sie alles ab), zweite Farbe versetzt
  const band = (farbe: string, v: number) => <div style={{position: 'absolute', top: '-20%', bottom: '-20%', width: '130%', background: farbe,
    left: `${r * (-140 + (k - v) * 280)}%`, transform: `skewX(${-12 * r}deg)`}} />;
  return <AbsoluteFill style={{overflow: 'hidden'}}>{band(T.a2, 0)}{band(T.a1, 0.15)}</AbsoluteFill>;
};

const Titel: React.FC<{z: Szene; lt: number}> = ({z, lt}) => {
  const k = useSpring(lt), m = interpolate(lt, [0.35, 0.8], [0, 100], {...clamp, easing: outE});
  const z1 = z.zeile1 || '', z2 = z.zeile2 || '';
  return (
    <div style={{position: 'absolute', left: 70, right: 70, top: 470, textAlign: 'center', transform: `translateY(${(1 - k) * 60}px)`, opacity: k}}>
      {z.icon ? <div style={{margin: '0 auto 34px', width: 150, height: 150, borderRadius: 38, background: T.dunkel ? T.karte : T.ink, color: T.dunkel ? T.a1 : T.bg,
        border: `2px solid ${T.rand}`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: KOPF, fontSize: 70, transform: `scale(${0.6 + 0.4 * k})`}}>{String(z.icon).slice(0, 3)}</div> : null}
      {/* S3 (Video-QC 13.12.: Grossschrift zerfiel mitten im Wort): Groesse so, dass jedes Wort ganz in die Zeile passt */}
      {(() => {const [g, txt] = setzen(z1, 900, z1.length <= 12 ? 140 : z1.length <= 20 ? 116 : 96, 64, KOPF === KOPF_STANDARD ? 0.74 : 0.62, 3);
        return <div style={{fontFamily: KOPF, fontSize: g, lineHeight: 1.04, color: T.ink, letterSpacing: -1, wordBreak: 'keep-all', overflowWrap: 'normal', hyphens: 'manual'}}>{txt}</div>;})()}
      {z2 ? <div style={{marginTop: 22, display: 'inline-block', position: 'relative', fontFamily: SANS, fontWeight: 800, fontSize: z2.length <= 22 ? 70 : 58, color: T.ink, lineHeight: 1.25}}>
        <span style={{position: 'absolute', left: -8, right: -8, bottom: T.dunkel ? 0 : 6, height: T.dunkel ? '100%' : '44%', background: T.a2, opacity: T.dunkel ? 0.85 : 1, clipPath: `inset(0 ${100 - m}% 0 0)`, zIndex: 0}} />
        <span style={{position: 'relative', color: T.dunkel ? '#111' : T.ink, mixBlendMode: T.dunkel ? 'normal' : 'multiply'}}>{z2}</span></div> : null}
    </div>
  );
};

const Chat: React.FC<{z: Szene; lt: number; d: number}> = ({z, lt, d}) => {
  const k = useSpring(lt);
  const p = String(z.prompt || ''), a = kurz(String(z.antwort || ''), 150);
  const n = Math.round(interpolate(lt, [0.2, Math.min(1.1, d * 0.35)], [0, p.length], clamp));
  const ws = a.split(' '), m = Math.round(interpolate(lt, [Math.min(1.3, d * 0.4), Math.max(1.6, d - 0.3)], [0, ws.length], clamp));
  const gut = z.seite === 'nachher';
  return (
    <div style={{position: 'absolute', left: 60, right: 60, top: 400, transform: `scale(${0.9 + 0.1 * k}) translateY(${(1 - k) * 80}px)`, opacity: k}}>
      <Fenster titel={z.fenster || 'ki-chat'} rand={gut ? T.ok : undefined}>
        {z.hinweis ? <div style={{textAlign: 'right', marginTop: -10, marginBottom: 18, fontFamily: SANS, fontWeight: 700, fontSize: 32, color: T.ink, opacity: 0.75}}>{z.hinweis}</div> : null}
        <div style={{display: 'flex', justifyContent: 'flex-end'}}>
          <div style={{maxWidth: 760, background: T.dunkel ? 'rgba(255,255,255,0.10)' : '#F0EDE6', color: T.ink, fontFamily: SANS, fontWeight: 600, fontSize: 40, lineHeight: 1.3,
            padding: '20px 26px', borderRadius: '28px 28px 8px 28px'}}>{p.slice(0, n)}{n < p.length ? <span style={{opacity: Math.sin(lt * 14) > 0 ? 1 : 0}}>|</span> : null}</div>
        </div>
        {m > 0 ? <div style={{marginTop: 26, fontFamily: SANS, fontWeight: 500, fontSize: 40, lineHeight: 1.38, color: T.ink, opacity: gut ? 1 : 0.85,
          textDecoration: z.durchstreichen ? `line-through ${T.bad} 3px` : undefined}}>{ws.slice(0, m).join(' ')}</div> : null}
        {z.marke && lt > d * 0.55 ? <div style={{marginTop: 24, display: 'inline-block', fontFamily: SANS, fontWeight: 800, fontSize: 32, color: '#fff',
          background: gut ? T.ok : T.bad, padding: '8px 20px', borderRadius: 999, transform: `scale(${interpolate(lt - d * 0.55, [0, 0.2], [1.6, 1], clamp)})`}}>{z.marke}</div> : null}
      </Fenster>
    </div>
  );
};

const VorherNachher: React.FC<{z: Szene; lt: number}> = ({z, lt}) => {
  const k1 = useSpring(lt), k2 = useSpring(lt, 0.45), strich = interpolate(lt, [0.3, 0.9], [0, 100], clamp);
  const durch = z.strich !== false;   // Themenkarten: A/B-Vergleiche ohne Durchstreichen
  const box = (lab: string, txt: string, gut: boolean, k: number) => (
    <Karte style={{padding: '30px 34px', marginBottom: 30, transform: `translateY(${(1 - k) * 90}px)`, opacity: k, border: `3px solid ${gut ? T.ok : T.rand}`}}>
      <div style={{fontFamily: MONO, fontWeight: 700, fontSize: 26, letterSpacing: 2, color: gut ? T.ok : durch ? T.bad : T.mute, marginBottom: 14}}>{lab}</div>
      <div style={{fontFamily: SANS, fontWeight: gut ? 700 : 500, fontSize: txt.length <= 28 ? 60 : 38, lineHeight: 1.36, color: T.ink, position: 'relative', opacity: gut ? 1 : 0.7}}>
        {kurz(txt, gut ? 120 : 110)}
        {!gut && durch ? <div style={{position: 'absolute', left: 0, top: '50%', height: 4, width: `${strich}%`, background: T.bad}} /> : null}
      </div>
    </Karte>
  );
  return <div style={{position: 'absolute', left: 60, right: 60, top: 360}}>{box(z.label_v || 'VORHER', z.vorher || '', false, k1)}{box(z.label_n || 'NACHHER', z.nachher || '', true, k2)}</div>;
};

const Zahl: React.FC<{z: Szene; lt: number}> = ({z, lt}) => {
  const ziel = parseFloat(String(z.wert).replace(/[^\d.]/g, '')) || 0;
  const k = interpolate(lt, [0.05, 0.9], [0, 1], {...clamp, easing: outE});
  const w = Math.round(ziel * k);
  const ganz = /^\d+$/.test(String(z.wert));   // '2,5' oder '1.000' nicht hochzaehlen, sondern wie auf der Karte zeigen
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 560, textAlign: 'center'}}>
      {z.ueber ? <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 56, color: T.ink, margin: '0 90px 14px'}}>{z.ueber}</div> : null}
      <div style={{fontFamily: KOPF, fontSize: fit(String(z.wert), 300, 860, 0.66), color: T.a1, lineHeight: 1, textShadow: T.dunkel ? `0 0 60px ${T.glow}` : undefined}}>{ganz ? (Number(z.wert) >= 1900 && Number(z.wert) <= 2100 ? String(w) : w.toLocaleString('de-DE')) : String(z.wert)}</div>
      <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 56, color: T.ink, marginTop: 10}}>{z.einheit || ''}</div>
      {z.unter ? <div style={{fontFamily: SANS, fontWeight: 500, fontSize: 38, color: T.mute, margin: '18px 110px 0', lineHeight: 1.25}}>{z.unter}</div> : null}
    </div>
  );
};

const Balken: React.FC<{z: Szene; lt: number}> = ({z, lt}) => {
  const max = Math.max(Number(z.max) || 0, Number(z.a_wert) || 0, Number(z.b_wert) || 0, 1);
  const zeile = (lab: string, w: number, farbe: string, verz: number) => {
    const k = interpolate(lt, [0.2 + verz, 1.1 + verz], [0, 1], {...clamp, easing: outE});
    return (
      <div style={{marginBottom: 44}}>
        <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: SANS, fontWeight: 700, fontSize: 40, color: T.ink, marginBottom: 14}}>
          <span>{lab}</span><span style={{fontFamily: MONO}}>{Math.round(w * k)}{z.einheit || ''}</span></div>
        <div style={{height: 46, borderRadius: 23, background: T.dunkel ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.07)', overflow: 'hidden'}}>
          <div style={{height: '100%', width: `${(w / max) * 100 * k}%`, background: farbe, borderRadius: 23}} /></div>
      </div>
    );
  };
  return (
    <div style={{position: 'absolute', left: 80, right: 80, top: 520}}>
      <Karte style={{padding: '50px 50px 16px'}}>{zeile(z.a_label || 'Mit Trick', Number(z.a_wert) || 0, T.ok, 0)}{zeile(z.b_label || 'Ohne', Number(z.b_wert) || 0, T.bad, 0.25)}</Karte>
    </div>
  );
};

const Liste: React.FC<{z: Szene; lt: number; d: number; slots?: boolean}> = ({z, lt, d, slots}) => {
  const ps: string[] = (z.punkte || []).slice(0, 5);
  const takt = Math.max(0.35, Math.min(0.9, (d - 0.6) / Math.max(1, ps.length)));
  return (
    <div style={{position: 'absolute', left: 80, right: 80, top: 420}}>
      {z.ueber ? <div style={{fontFamily: KOPF, fontSize: 64, color: T.ink, marginBottom: 34}}>{z.ueber}</div> : null}
      {ps.map((p, i) => {
        const an = lt > 0.15 + i * takt;
        const k = interpolate(lt, [0.15 + i * takt, 0.35 + i * takt], [0, 1], {...clamp, easing: outE});
        return (
          <div key={i} style={{display: 'flex', alignItems: 'center', gap: 24, marginBottom: 24, padding: '24px 30px', borderRadius: 26,
            border: an || !slots ? `2px solid ${T.rand}` : `3px dashed ${T.mute}`, background: an || !slots ? T.karte : 'transparent',
            opacity: slots ? 1 : k, transform: `translateX(${(1 - k) * (slots ? 0 : 80)}px) scale(${slots && an ? 0.96 + 0.04 * k : 1})`}}>
            <div style={{width: 56, height: 56, borderRadius: 28, flexShrink: 0, background: an ? T.ok : 'transparent', border: `3px solid ${an ? T.ok : T.mute}`,
              color: '#fff', fontFamily: SANS, fontWeight: 900, fontSize: 34, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{an ? '✓' : i + 1}</div>
            <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 42, color: T.ink, opacity: an || !slots ? 1 : 0}}>{p}</div>
          </div>
        );
      })}
    </div>
  );
};

const Klick: React.FC<{z: Szene; lt: number; d: number}> = ({z, lt, d}) => {
  const k = useSpring(lt), tk = Math.min(1.4, d * 0.5);
  const cx = interpolate(lt, [0.2, tk], [820, 540], {...clamp, easing: Easing.inOut(Easing.cubic)}), cy = interpolate(lt, [0.2, tk], [1250, 860], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const druck = interpolate(lt, [tk, tk + 0.08, tk + 0.2], [1, 0.9, 1], clamp), fertig = lt > tk + 0.15;
  return (
    <>
      <div style={{position: 'absolute', left: 90, right: 90, top: 520, transform: `scale(${0.92 + 0.08 * k})`, opacity: k}}>
        <Karte style={{padding: '46px 46px 56px', textAlign: 'center'}}>
          <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 46, color: T.ink, marginBottom: 34}}>{z.frage || ''}</div>
          <div style={{display: 'inline-block', fontFamily: SANS, fontWeight: 800, fontSize: 44, color: '#fff', background: T.a1, padding: '22px 52px', borderRadius: 999,
            transform: `scale(${druck})`, boxShadow: `0 14px 40px ${T.glow}`}}>{z.knopf || 'Los'}</div>
          {fertig ? <div style={{marginTop: 34, fontFamily: SANS, fontWeight: 700, fontSize: 40, color: T.ok, opacity: interpolate(lt - tk, [0.15, 0.35], [0, 1], clamp)}}>✓ {z.ergebnis || ''}</div> : null}
        </Karte>
      </div>
      <svg width="70" height="90" viewBox="0 0 24 30" style={{position: 'absolute', left: cx, top: cy, transform: `scale(${druck})`, filter: 'drop-shadow(0 6px 10px rgba(0,0,0,0.35))'}}>
        <path d="M2 2 L2 24 L8 18 L12 28 L16 26 L12 17 L20 17 Z" fill={T.dunkel ? '#fff' : '#111'} stroke={T.dunkel ? '#111' : '#fff'} strokeWidth="1.6" /></svg>
    </>
  );
};

const Terminal: React.FC<{z: Szene; lt: number; d: number}> = ({z, lt, d}) => {
  const zs: string[] = (z.zeilen || []).slice(0, 6), alle = zs.join('\n');
  const n = Math.round(interpolate(lt, [0.2, Math.max(0.8, d - 0.4)], [0, alle.length], clamp));
  return (
    <div style={{position: 'absolute', left: 60, right: 60, top: 440, opacity: useSpring(lt)}}>
      <Karte style={{background: '#0B0B0F', border: '2px solid rgba(255,255,255,0.12)', padding: '30px 34px 40px'}}>
        <div style={{display: 'flex', gap: 12, marginBottom: 24}}>{['#FF5F57', '#FEBC2E', '#28C840'].map((c) => <div key={c} style={{width: 18, height: 18, borderRadius: 9, background: c}} />)}</div>
        <pre style={{margin: 0, fontFamily: MONO, fontSize: 36, lineHeight: 1.5, color: '#E6FFE9', whiteSpace: 'pre-wrap'}}>
          {alle.slice(0, n).split('\n').map((l, i) => <div key={i}><span style={{color: T.a1}}>{'> '}</span>{l}</div>)}</pre>
      </Karte>
    </div>
  );
};

const Maskottchen: React.FC<{x: number; farbe: string; form: 'drei' | 'vier'; t: number; spricht: boolean}> = ({x, farbe, form, t, spricht}) => (
  <div style={{position: 'absolute', left: x, top: 1060 + Math.sin(t * 2.2 + x) * 10, width: 200, textAlign: 'center'}}>
    <svg width="200" height="230" viewBox="0 0 100 115">
      {form === 'drei' ? <path d="M50 4 L88 52 L12 52 Z" fill={farbe} /> : <rect x="16" y="10" width="68" height="44" rx="10" fill={farbe} />}
      <rect x="32" y="30" width="36" height="12" rx="6" fill="#0E1A1F" />
      <circle cx="42" cy="36" r="3" fill="#fff" /><circle cx="58" cy="36" r="3" fill="#fff" />
      <rect x="30" y="58" width="40" height={spricht ? 34 + Math.abs(Math.sin(t * 18)) * 4 : 34} rx="16" fill={farbe} opacity="0.85" />
      <circle cx="50" cy="75" r="8" fill="#0E1A1F" />
    </svg>
  </div>
);

const Dialog: React.FC<{z: Szene; lt: number; d: number; t: number}> = ({z, lt, d, t}) => {
  const zweit = lt > d * 0.48;
  const blase = (txt: string, links: boolean, k: number) => (
    <div style={{position: 'absolute', [links ? 'left' : 'right']: 70, top: links ? 520 : 760, maxWidth: 720, transform: `scale(${k})`, transformOrigin: links ? 'bottom left' : 'bottom right', opacity: k}}>
      <Karte style={{padding: '28px 34px', borderRadius: links ? '34px 34px 34px 8px' : '34px 34px 8px 34px'}}>
        <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 42, lineHeight: 1.3, color: T.ink}}>{txt}</div></Karte>
    </div>
  );
  const k1 = useSpring(lt), k2 = useSpring(lt, d * 0.48);
  return (
    <>
      {blase(String(z.a || ''), true, k1)}
      {zweit ? blase(String(z.b || ''), false, k2) : null}
      <Maskottchen x={110} farbe={T.a1} form="drei" t={t} spricht={!zweit} />
      <Maskottchen x={770} farbe={T.a2} form="vier" t={t} spricht={zweit} />
    </>
  );
};

const Wort: React.FC<{z: Szene; lt: number}> = ({z, lt}) => {
  const ws: string[] = (z.worte || []).slice(0, 3);
  return (
    <div style={{position: 'absolute', left: 50, right: 50, top: 520, textAlign: 'center'}}>
      {ws.map((w, i) => {
        const k = interpolate(lt, [i * 0.22, i * 0.22 + 0.16], [0, 1], {...clamp, easing: outE});
        return <div key={i} style={{fontFamily: KOPF, fontSize: fit(w, 190, 960, 0.82), lineHeight: 1.02, color: i === ws.length - 1 ? T.a1 : T.ink,
          opacity: k, transform: `scale(${1.8 - 0.8 * k})`, filter: `blur(${(1 - k) * 8}px)`}}>{w}</div>;
      })}
    </div>
  );
};

// Preisschilder (Themenkarten)
const Preis: React.FC<{z: Szene; lt: number}> = ({z, lt}) => {
  const ps: {label?: string; preis: string}[] = (z.posten || []).slice(0, 3);
  return (
    <div style={{position: 'absolute', left: 110, right: 110, top: 380, display: 'flex', flexDirection: 'column', gap: 30}}>
      {ps.map((p, i) => {
        const k = interpolate(lt, [i * 0.3, i * 0.3 + 0.25], [0, 1], {...clamp, easing: outE});
        return (
          <Karte key={i} style={{padding: '30px 40px 34px', textAlign: 'center', opacity: k, transform: `scale(${1.25 - 0.25 * k}) rotate(${i % 2 ? 2 : -2}deg)`}}>
            {p.label ? <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 40, color: T.mute, marginBottom: 8}}>{p.label}</div> : null}
            <div style={{fontFamily: KOPF, fontSize: fit(p.preis, ps.length > 2 ? 110 : 160, 760, 0.66), lineHeight: 1.1, color: i ? T.a1 : T.ink}}>{p.preis}</div>
          </Karte>
        );
      })}
    </div>
  );
};

// Handy mit Nachrichten (Themenkarten)
const Telefon: React.FC<{z: Szene; lt: number; d: number}> = ({z, lt, d}) => {
  const k = useSpring(lt);
  const ns: string[] = (z.nachrichten || []).slice(0, 4);
  const lang = ns.join('').length > 150;
  return (
    <div style={{position: 'absolute', left: 190, width: 700, top: 290, height: 700, borderRadius: 70, background: '#111318', padding: 18, boxShadow: '0 30px 70px rgba(0,0,0,0.35)',
      transform: `translateY(${(1 - k) * 120}px)`, opacity: k}}>
      <div style={{position: 'relative', width: '100%', height: '100%', borderRadius: 54, background: T.bg2, overflow: 'hidden'}}>
        <div style={{margin: '18px auto 0', width: 180, height: 34, borderRadius: 17, background: '#111318'}} />
        {z.titel ? <div style={{textAlign: 'center', fontFamily: SANS, fontWeight: 800, fontSize: 36, color: T.ink, padding: '20px 30px', borderBottom: `2px solid ${T.rand}`}}>{z.titel}</div> : null}
        <div style={{padding: '30px 30px'}}>
          {ns.map((n, i) => {
            const takt = Math.min(0.8, Math.max(0.25, (d - 0.5) / Math.max(1, ns.length)));
            const e = interpolate(lt, [0.15 + i * takt, 0.35 + i * takt], [0, 1], {...clamp, easing: outE});
            return <div key={i} style={{display: 'flex', justifyContent: i % 2 ? 'flex-end' : 'flex-start', marginBottom: 22, opacity: e, transform: `translateY(${(1 - e) * 40}px)`}}>
              <div style={{maxWidth: 540, background: i % 2 ? T.a1 : T.karte, color: i % 2 ? (T.dunkel ? '#000' : '#fff') : T.ink, border: `2px solid ${T.rand}`, borderRadius: 30,
                padding: '20px 28px', fontFamily: SANS, fontWeight: 700, fontSize: lang ? 34 : 42, lineHeight: 1.3}}>{n}</div></div>;
          })}
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- Tracker (zieht sich durchs ganze Video)
const Tracker: React.FC<{tr: StudioProps['tracker']; szenen: Szene[]; t: number; tag?: string}> = ({tr, szenen, t, tag}) => {
  if (!tr || tr.art === 'keiner') return null;
  const max = Math.max(1, ...szenen.map((z) => z.schritt || 0));
  const jetzt = szenen.filter((z) => t >= z.s && (z.schritt || 0) > 0).reduce((m, z) => Math.max(m, z.schritt || 0), 0);
  if (tr.art === 'brotkrumen') return tag ? (
    <div style={{position: 'absolute', top: 240, width: '100%', textAlign: 'center', fontFamily: MONO, fontWeight: 700, fontSize: 36, letterSpacing: 5, color: T.ink, opacity: 0.55}}>{tag.toUpperCase()}</div>) : null;
  if (tr.art === 'ampeln') return (
    <div style={{position: 'absolute', top: 200, width: '100%', display: 'flex', justifyContent: 'center', gap: 26}}>
      {Array.from({length: max}).map((_, i) => {
        const an = i < jetzt;
        return <div key={i} style={{width: 120, height: 120, borderRadius: 26, background: T.dunkel ? '#15151B' : '#E7E2D8', border: `2px solid ${T.rand}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          <div style={{width: 70, height: 70, borderRadius: 35, background: an ? T.ok : T.bad, boxShadow: `0 0 ${an ? 40 : 18}px ${an ? T.ok : T.bad}`, opacity: an ? 1 : 0.55}} /></div>;
      })}
    </div>
  );
  const labels = tr.labels && tr.labels.length ? tr.labels.slice(0, 5) : Array.from({length: max}).map((_, i) => String(i + 1));
  return (
    <div style={{position: 'absolute', top: 210, left: 60, right: 60, display: 'flex', justifyContent: 'space-between', gap: 14}}>
      {labels.map((l, i) => {
        const an = i < jetzt, akt = i === jetzt - 1;
        return <div key={i} style={{flex: 1, textAlign: 'center', padding: '16px 0', borderRadius: 22, fontFamily: SANS, fontWeight: 800, fontSize: fit(l, 34, 170, 0.6),
          background: akt ? T.a1 : an ? (T.dunkel ? 'rgba(255,255,255,0.12)' : '#fff') : 'transparent', color: akt ? '#fff' : an ? T.ink : T.mute,
          border: an ? `2px solid ${T.rand}` : `2px dashed ${T.mute}`, transform: `scale(${akt ? 1.06 : 1})`}}>{l}</div>;
      })}
    </div>
  );
};

// ---------------------------------------------------------------- Untertitel: aktives Wort im Textmarker (Vorbild promptifex)
const Untertitel: React.FC<{woerter: Wort[]; t: number}> = ({woerter, t}) => {
  const jetzt = wortgruppe(woerter, t);
  if (!jetzt) return null;
  const {gruppe, aktiv} = jetzt;
  return (
    <div style={{position: 'absolute', left: 60, right: 60, top: 1430, textAlign: 'center'}}>
      {gruppe.map((w, k) => {
        const akt = k === aktiv;
        return <span key={k} style={{display: 'inline-block', margin: '0 8px', padding: '4px 16px', borderRadius: 14, fontFamily: SANS, fontWeight: 900, fontSize: 58,
          color: akt ? '#111' : T.ink, background: akt ? T.a2 : 'transparent', transform: `scale(${akt ? 1.06 : 1})`,
          textShadow: akt || !T.dunkel ? undefined : '0 4px 18px rgba(0,0,0,0.6)'}}>{w.t.replace(/[*]/g, '')}</span>;
      })}
    </div>
  );
};

const Abstimmung: React.FC<{c: NonNullable<Cta>; t: number; sprache?: string}> = ({c, t, sprache}) => {
  const lt = t - c.s;
  const z = (txt: string, b: string, i: number) => {
    const k = interpolate(lt, [0.25 + i * 0.15, 0.5 + i * 0.15], [0, 1], {...clamp, easing: outE});
    return <Karte style={{display: 'flex', alignItems: 'center', gap: 26, padding: '26px 30px', marginTop: 24, transform: `translateX(${(1 - k) * 120}px)`, opacity: k}}>
      <div style={{width: 76, height: 76, borderRadius: 22, background: i ? T.a2 : T.a1, color: '#111', fontFamily: KOPF, fontSize: 44, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{b}</div>
      <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 46, color: T.ink}}>{txt}</div></Karte>;
  };
  return (
    <div style={{position: 'absolute', left: 80, right: 80, top: 470}}>
      <div style={{fontFamily: KOPF, fontSize: fit(c.frage, 96, 920, 0.6), lineHeight: 1.05, color: T.ink, opacity: interpolate(lt, [0, 0.25], [0, 1], clamp)}}>{c.frage}</div>
      {z(c.a, 'A', 0)}{z(c.b, 'B', 1)}
      <div style={{marginTop: 30, fontFamily: MONO, fontWeight: 700, fontSize: 30, letterSpacing: 3, color: T.mute}}>{sprache === 'de' ? 'KOMMENTIER A ODER B' : 'COMMENT A OR B'}</div>
    </div>
  );
};

// ---------------------------------------------------------------- Komposition
export const TryStudio: React.FC<StudioProps> = (p) => {
  const L = p.look ? LOOKS[p.look] || null : null;
  T = L ? L.pal : THEMES[p.theme || 'creme'] || THEMES.creme;
  KOPF = L ? L.kopf : KOPF_STANDARD;
  const f = useCurrentFrame(), {fps} = useVideoConfig(), t = f / fps;
  const idx = p.szenen.findIndex((z) => t >= z.s && t < z.e);
  const z = idx >= 0 ? p.szenen[idx] : null;
  const ctaAn = !!(p.cta && t >= p.cta.s);
  const kwAn = !!(L && p.kw && t >= p.kw.s);
  const coverAn = !!(L && p.cover && t < p.cover.e);   // S3: Frame 0 = Cover mit vollem Hook
  // Nico 12.12.: geteilte Szene -> Inhalt laeuft ueber die Originalzeit (basis_s/basis_e) weiter, kein Neustart der Animation
  const zb = z && z.basis_s != null ? {...z, s: z.basis_s, e: z.basis_e ?? z.e} : z;
  const lt0 = z ? t - z.s : 0;
  const lt = zb ? t - zb.s : 0, d = zb ? zb.e - zb.s : 1;
  const weiter = !!(z && z.basis_s != null && z.s > z.basis_s + 0.01);
  // Nico 12.12. (Trockenlauf): Frame 0 zeigte nur Untertitel, der Hook-Titel wurde erst eingeblendet. Szene 1 steht ab Bild 0 voll da.
  const start0 = idx === 0 ? 1 : 0;
  const ein = z ? (weiter || start0 ? 1 : interpolate(lt0, [0, 0.1], [0, 1], {...clamp, easing: outE})) : 1;
  // Punch-in: schneller Zoom mit Ueberschwingen auf das Detail, kurzer Blitz, danach langsames Nachziehen
  // S3 (Video-QC 13.12.: Chatfenster links angeschnitten): im Look Grundskalierung 1,0 und Punch-in hoechstens 1,08 -> max. 1,10 < 1080/960
  const zKl = z && z.zoom ? (L ? Math.min(1.08, z.zoom.k) : z.zoom.k) : 1;
  const zk = z && z.zoom ? interpolate(lt0, [0, 0.12, 0.24], [1, zKl * (L ? 1.0 : 1.06), zKl], {...clamp, easing: outE}) * (1 + (L ? 0.005 : 0.02) * Math.min(1, lt0 / Math.max(0.5, z.e - z.s))) : 1;
  const blitz = z && z.zoom ? interpolate(lt0, [0, 0.12], [0.35, 0], clamp) : 0;
  const sprichtAn = p.woerter.some((w) => t >= w.s - 0.05 && t <= w.e + 0.1);
  const inhalt = (s: Szene) => {
    switch (s.art) {
      case 'titel': return <Titel z={s} lt={lt + start0} />;
      case 'chat': return <Chat z={s} lt={lt} d={d} />;
      case 'vorher_nachher': return <VorherNachher z={s} lt={lt} />;
      case 'zahl': return <Zahl z={s} lt={lt} />;
      case 'balken': return <Balken z={s} lt={lt} />;
      case 'liste': return <Liste z={s} lt={lt} d={d} />;
      case 'slots': return <Liste z={s} lt={lt} d={d} slots />;
      case 'klick': return <Klick z={s} lt={lt} d={d} />;
      case 'terminal': return <Terminal z={s} lt={lt} d={d} />;
      case 'dialog': return <Dialog z={s} lt={lt} d={d} t={t} />;
      case 'symbol': return <Symbol z={s} lt={lt0} />;
      case 'preis': return <Preis z={s} lt={lt} />;
      case 'telefon': return <Telefon z={s} lt={lt} d={d} />;
      default: return <Wort z={s} lt={lt} />;
    }
  };
  const basis = L ? 1.0 + 0.015 * Math.min(1, lt / Math.max(d, 0.5)) : 1.05 + 0.03 * Math.min(1, lt / Math.max(d, 0.5));
  const szeneAn = !ctaAn && !coverAn && !!z;
  return (
    <AbsoluteFill style={{background: T.bg}}>
      <Fonts />
      {L ? <LookFonts /> : null}
      {L ? <LookGrund L={L} t={t} /> : <Grund t={t} />}
      {p.serie && idx === 0 && !coverAn ? <div style={{position: 'absolute', top: 120, width: '100%', textAlign: 'center'}}>
        <span style={{fontFamily: MONO, fontWeight: 700, fontSize: 30, letterSpacing: 4, color: T.mute, border: `2px solid ${T.rand}`, padding: '10px 26px', borderRadius: 999}}>{p.serie}</span></div> : null}
      {!ctaAn && !coverAn ? <Tracker tr={p.tracker} szenen={p.szenen} t={t} tag={z?.tag} /> : null}
      {szeneAn && z ? <AbsoluteFill style={z.zoom ? {transform: `scale(${zk})`, transformOrigin: `${z.zoom.x}% ${z.zoom.y}%`} : undefined}>
        <AbsoluteFill style={{opacity: ein, transform: `translateY(${(1 - ein) * 30 + (z.art === 'dialog' ? 0 : 90)}px) scale(${basis})`, transformOrigin: '50% 40%'}}>{inhalt(z)}</AbsoluteFill>
      </AbsoluteFill> : null}
      {coverAn && L ? <Cover L={L} c={p.cover!} t={t} sprache={p.sprache} /> : null}
      {blitz > 0 && szeneAn ? <AbsoluteFill style={{background: '#FFFFFF', opacity: blitz}} /> : null}
      {szeneAn && z && z.zoom ? <AbsoluteFill style={{pointerEvents: 'none', opacity: interpolate(lt0, [0, 0.1], [0, 1], clamp),
        background: `radial-gradient(ellipse 62% 30% at ${z.zoom.x}% ${z.zoom.y}%, transparent 55%, ${T.dunkel ? 'rgba(0,0,0,0.7)' : 'rgba(20,20,20,0.14)'} 100%)`}} /> : null}
      {szeneAn && z && idx > 0 && !weiter ? <Wisch lt={lt0} i={idx} /> : null}
      {L ? <LookDeko L={L} t={t} dauer={p.dauer} spricht={sprichtAn} szenen={p.szenen} ctaAn={kwAn} idx={Math.max(0, idx)} /> : null}
      {ctaAn ? <Abstimmung c={p.cta!} t={t} sprache={p.sprache} /> : null}
      {szeneAn && z && z.art !== 'dialog' && !kwAn ? (L ? <LookCaptions L={L} woerter={p.woerter} t={t} /> : <Untertitel woerter={p.woerter} t={t} />) : null}
      {kwAn && L ? <KeywordCta L={L} c={p.kw!} t={t} /> : null}
      {kwAn && L ? <LookCaptions L={L} woerter={p.woerter} t={t} /> : null}
      <Audio src={staticFile(p.audio)} />
      {p.musik ? <Audio src={staticFile(p.musik)} loop volume={(fr) => (sprichtAn ? 0.08 : 0.16) * interpolate(fr / fps, [p.dauer - 1.2, p.dauer], [1, 0], clamp)} /> : null}
      {(p.sfx || []).map((s, i) => (
        <Sequence key={i} from={Math.max(0, Math.round(s.t * fps))} durationInFrames={Math.round(2 * fps)}>
          <Audio src={staticFile(s.f)} volume={s.v * 0.45} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
