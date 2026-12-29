// Aufruf: node tools/untertitel_probe.mjs   (Node ab 22.18, kein Netz, keine Pakete)
import assert from 'node:assert/strict';
import {wortgruppe} from '../studio/src/woerter.ts';

const satz = (text, d = 0.3, pause = 0) => text.split(' ').map((t, i) => ({s: i * (d + pause), e: i * (d + pause) + d, t}));
const w = satz('Through a window. He had already gone. „Wer war das?“ Niemand weiß es');
const alle = w.map((x) => wortgruppe(w, x.s + 0.1));
// Kein Satzende mitten in einer Gruppe, jedes Wort genau einmal aktiv und sichtbar
for (const [i, g] of alle.entries()) {
  assert.equal(g.gruppe[g.aktiv], w[i]);
  assert.ok(g.gruppe.length <= 3);
  assert.ok(g.gruppe.slice(0, -1).every((x) => !/[.!?]/.test(x.t)), g.gruppe.map((x) => x.t).join(' '));
}
assert.deepEqual([...new Set(alle.map((g) => g.gruppe.map((x) => x.t).join(' ')))],
  ['Through a window.', 'He had already', 'gone.', '„Wer war das?“', 'Niemand weiß es']);
// Markierung springt beim Wortbeginn um, nicht erst 0,15 s nach dem Ende des vorigen Wortes
assert.equal(wortgruppe(w, w[1].s).aktiv, 1);
assert.equal(wortgruppe(w, w[1].s - 0.05).aktiv, 0);
// Vor dem ersten, nach dem letzten Wort, in langer Pause und ohne Wörter kein Untertitel
const pause = satz('eins zwei', 0.3, 1);
for (const [liste, t] of [[w, -1], [w, 99], [pause, 0.8], [[], 0]]) assert.equal(wortgruppe(liste, t), null);
console.log('Untertitel: alle Prüfungen bestanden');
