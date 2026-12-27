import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { fit, GIB, type Pc, type Sized } from '../src/lib/fit.ts';

const raw = JSON.parse(readFileSync(new URL('../../content/models.json', import.meta.url), 'utf8')).models;
const models: Record<string, Sized> = Object.fromEntries(raw.map((m: any) => [m.id, { ...m, bytes: m.files.map((f: any) => f.bytes) }]));
const pc = (kind: Pc['kind'], vram: number, ram: number): Pc => ({ kind, vram, ram });
const ours = pc('nvidia', 12, 32);

test('sur notre PC, tout ce qui a été testé est annoncé testé', () => {
  for (const [id, m] of Object.entries(models)) if (m.tested) assert.equal(fit(m, ours), 'tested', id);
});
test('le calcul seul retrouve ce que nos tests ont montré', () => {
  for (const [id, m] of Object.entries(models)) if (m.tested) assert.ok(['fits', 'shared', 'cpu'].includes(fit({ ...m, tested: undefined }, ours)), id);
});
test('une carte AMD de même taille est calculée, pas annoncée testée', () => {
  assert.equal(fit(models.glimmer, pc('other', 12, 32)), 'fits');
});
test('plus de mémoire ne dégrade jamais le résultat', () => {
  const order = ['tested', 'fits', 'shared', 'cpu', 'slow', 'no'];
  for (const [id, m] of Object.entries(models)) for (const kind of ['nvidia', 'other', 'mac', 'none'] as const)
    for (const ram of [8, 16, 32, 64, 128]) {
      let last = 99;
      for (const vram of [4, 6, 8, 10, 12, 16, 24, 32]) {
        const r = order.indexOf(fit(m, pc(kind, vram, ram)));
        assert.ok(r <= last, `${id} ${kind} ${vram}/${ram}`); last = r;
      }
    }
});
test('chaque PC proposé a au moins un modèle pour discuter', () => {
  for (const kind of ['nvidia', 'other', 'mac', 'none'] as const) for (const ram of [8, 16, 32, 64, 128])
    assert.ok(raw.some((m: any) => m.use === 'chat' && ['fits', 'cpu', 'shared', 'tested'].includes(fit(models[m.id], pc(kind, 4, ram)))), `${kind} ${ram}`);
});
test('sans carte graphique, pas de vidéo', () => {
  assert.equal(fit(models['wan-5b'], pc('none', 0, 128)), 'no');
});
test('image : le plus gros fichier doit tenir, pas la somme', () => {
  const m = { use: 'draw', bytes: [5 * GIB, 5 * GIB] };
  assert.equal(fit(m, pc('nvidia', 8, 16)), 'fits');
  assert.equal(fit(m, pc('nvidia', 6, 16)), 'slow');
});
