// Untertitel-Gruppe zum Zeitpunkt t. Reine Rechnung ohne React, geprüft mit: node tools/untertitel_probe.mjs
export type Zeitwort = {s: number; e: number; t: string};
const SATZENDE = /[.!?…]["'”“»«)]*$/;

/** Bis zu drei Wörter, nie über ein Satzende hinweg. aktiv = das zuletzt begonnene Wort, kein Nachhängen am vorigen. */
export const wortgruppe = <W extends Zeitwort>(woerter: W[], t: number): {gruppe: W[]; aktiv: number} | null => {
  let i = -1;
  for (let k = 0; k < woerter.length && woerter[k].s - 0.02 <= t; k++) i = k;
  if (i < 0 || t >= woerter[i].e + 0.15) return null;
  let start = 0;
  for (let k = 1; k <= i; k++) if (k - start >= 3 || SATZENDE.test(woerter[k - 1].t)) start = k;
  let ende = start + 1;
  while (ende < woerter.length && ende - start < 3 && !SATZENDE.test(woerter[ende - 1].t)) ende++;
  return {gruppe: woerter.slice(start, ende), aktiv: i - start};
};
