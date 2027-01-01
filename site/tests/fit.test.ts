import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { answer, best, fit, GIB, GOOD, options, type Build, type Model, type Pc } from '../src/lib/fit.ts';
import { GPUS, readRenderer } from '../src/lib/gpus.ts';

const models: Model[] = JSON.parse(readFileSync(new URL('../../content/models.json', import.meta.url), 'utf8')).models;
const by = (id: string) => models.find((m) => m.id === id)!;
const pc = (kind: Pc['kind'], vram: number, ram: number): Pc => ({ kind, vram, ram });
const uses = [...new Set(models.map((m) => m.use))];
const file = (gib: number) => ({ repo: 'a/b', path: 'x', bytes: gib * GIB });

test('ce qui a été testé chez nous est annoncé testé, et le calcul seul le retrouve', () => {
  for (const m of models) for (const b of m.builds) if (b.tested) {
    assert.equal(fit(m, b, pc('nvidia', 12, 32)), 'tested', m.id);
    assert.ok(GOOD.includes(fit(m, { ...b, tested: undefined }, pc('nvidia', 12, 32))), m.id);
  }
});
test('une carte AMD identique est calculée, pas annoncée testée', () => {
  assert.equal(best(by('glimmer'), pc('other', 12, 32)).fit, 'fits');
});
test('plus de mémoire ne dégrade jamais la réponse', () => {
  const rank = { no: 0, slow: 1, yes: 2 };
  for (const use of uses) for (const kind of ['nvidia', 'other', 'mac', 'none'] as const) for (const ram of [8, 16, 32, 64, 128]) {
    let last = 0;
    for (const vram of [4, 6, 8, 10, 12, 16, 24, 32, 48]) {
      const r = rank[answer(options(models, use, pc(kind, vram, ram)))];
      assert.ok(r >= last, `${use} ${kind} ${vram}/${ram}`); last = r;
    }
  }
});
test('tout PC peut au moins discuter, écouter et parler', () => {
  for (const kind of ['nvidia', 'other', 'mac', 'none'] as const) for (const ram of [8, 16, 32]) for (const use of ['chat', 'listen', 'speak'])
    assert.equal(answer(options(models, use, pc(kind, 4, ram))), 'yes', `${kind} ${ram} ${use}`);
});
test('la version choisie suit la machine', () => {
  const tag = (v: number, r: number) => best(by('qwen4'), pc('nvidia', v, r)).build.tag;
  assert.equal(tag(12, 32), 'UD-IQ3_XXS'); // la version testée, plutôt qu'une plus lourde qui déborde trop
  assert.equal(options(models, 'chat', pc('nvidia', 8, 16)).main!.model.id, 'gemma-4-12b');
  assert.equal(tag(24, 64), 'UD-Q4_K_M');
  assert.equal(options(models, 'chat', pc('nvidia', 24, 32)).main!.model.id, 'gemma-4-31b');
  assert.equal(options(models, 'chat', pc('none', 0, 8)).main!.model.id, 'qwen3.5-2b');
});
test('le conseil dépend du PC et des classements, pas de ce que nous avons testé', () => {
  const main = (use: string, v: number, r: number) => options(models, use, pc('nvidia', v, r)).main!;
  const top = main('work', 32, 64); // RTX 5090 et 64 Go : pas un modèle compressé pour notre carte de 12 Go
  assert.equal(top.model.id, 'mistral-5-nano');
  assert.ok(top.fit !== 'tested' && !top.build.squeezed);
  assert.equal(main('see', 32, 64).model.id, 'gemma-4-31b-vision');
  // Une version très compressée n'est jamais conseillée si un modèle à l'aise garde 4 bits ou plus.
  for (const use of uses) for (const v of [8, 12, 16, 24, 32, 48]) for (const r of [16, 32, 64, 128]) {
    const o = options(models, use, pc('nvidia', v, r));
    if (o.main?.build.squeezed) for (const c of [o.light, o.other]) assert.ok(!c || c.build.squeezed || c.fit !== 'fits', `${use} ${v}/${r}`);
  }
  // Plus de mémoire ne fait jamais choisir une version plus légère du même modèle.
  for (const id of new Set(models.map((m) => m.id))) { let last = 0; for (const v of [12, 16, 24, 32, 48]) { const c = best(by(id), pc('nvidia', v, 64)), size = c.build.files.reduce((s, f) => s + f.bytes, 0); if (GOOD.includes(c.fit)) { assert.ok(size >= last, `${id} ${v}`); last = size; } } }
});
test('les options sont distinctes et la légère est plus légère', () => {
  for (const use of uses) for (const vram of [4, 8, 12, 24]) {
    const o = options(models, use, pc('nvidia', vram, 32));
    const ids = [o.main, o.light, o.other, ...o.rest].filter(Boolean).map((c) => c!.model.id);
    assert.equal(new Set(ids).size, ids.length);
    assert.equal(ids.length, models.filter((m) => m.use === use).length);
  }
});
test('pas de vidéo ni d’image sans carte graphique ; annonce de l’éditeur prise en compte', () => {
  for (const use of ['draw', 'film']) assert.equal(answer(options(models, use, pc('none', 0, 128))), 'no');
  assert.equal(best(by('wan-5b'), pc('nvidia', 8, 32)).fit, 'claimed');
});
test('image : le plus gros fichier doit tenir, pas la somme', () => {
  const b: Build = { files: [file(5), file(5)] };
  assert.equal(fit({ use: 'draw' }, b, pc('nvidia', 8, 16)), 'fits');
  assert.equal(fit({ use: 'draw' }, b, pc('nvidia', 6, 16)), 'slow');
});

test('les cartes graphiques sont reconnues', () => {
  const name = (s: string) => { const f = readRenderer(s); return f?.kind === 'gpu' ? `${f.gpu.name} ${f.gpu.vram.join('/')}` : f?.kind === 'brand' ? f.brand : f?.kind ?? null; };
  const cases: [string, string | null][] = [
    ['ANGLE (NVIDIA, NVIDIA GeForce RTX 4070 SUPER (0x00002783) Direct3D11 vs_5_0 ps_5_0, D3D11)', 'RTX 4070 SUPER 12'],
    ['ANGLE (NVIDIA, NVIDIA GeForce RTX 4070 Ti SUPER Direct3D11 vs_5_0 ps_5_0, D3D11)', 'RTX 4070 Ti SUPER 16'],
    ['ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 4070/PCIe/SSE2, OpenGL 4.5.0)', 'RTX 4070 12'],
    ['ANGLE (NVIDIA, NVIDIA GeForce RTX 4070 Laptop GPU (0x2820) Direct3D11 vs_5_0 ps_5_0, D3D11)', 'RTX 4070 Laptop 8'],
    ['ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 (0x2504) Direct3D11)', 'RTX 3060 12/8'],
    ['ANGLE (AMD, AMD Radeon RX 7800 XT (0x747E) Direct3D11 vs_5_0 ps_5_0, D3D11)', 'RX 7800 XT 16'],
    ['AMD Radeon RX 7900XTX (radeonsi, navi31, LLVM 19)', 'RX 7900 XTX 24'],
    ['ANGLE (Intel, Intel(R) Arc(TM) B580 Graphics Direct3D11)', 'Arc B580 12'],
    ['ANGLE (Intel, Intel(R) UHD Graphics 620 (0x5917) Direct3D11)', 'none'],
    ['ANGLE (AMD, AMD Radeon(TM) Graphics (0x1681) Direct3D11)', 'none'],
    ['ANGLE (Apple, ANGLE Metal Renderer: Apple M3 Pro, Unspecified Version)', 'mac'],
    ['Apple GPU', 'mac'],
    ['NVIDIA GeForce GTX 980, or similar', 'nvidia'],
    ['Radeon HD 5850, or similar', null],
    ['ANGLE (NVIDIA, NVIDIA GeForce RTX 6090 Direct3D11)', 'nvidia'],
    ['ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero)), SwiftShader driver)', null],
    ['', null],
  ];
  for (const [s, want] of cases) assert.equal(name(s), want, s);
  for (const g of GPUS) assert.equal(name(`ANGLE (X, ${g.kind === 'nvidia' ? 'NVIDIA GeForce ' : g.name.startsWith('Arc') ? 'Intel(R) ' : 'AMD Radeon '}${g.name}${/Laptop/.test(g.name) ? ' GPU' : ''} (0x1) Direct3D11)`)?.split(' ').slice(0, -1).join(' '), g.name);
});
