import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { baseName, distinct, haystack, plan, remaining, remote, siblings, stats } from '../src/lib/bench.ts';
import { family, tint } from '../src/lib/families.ts';
import { GOOD, shortlist, total, type Model, type Pc } from '../src/lib/fit.ts';
import { readRepo, repoOf } from '../src/lib/hub.ts';

const skills = ['follow', 'math', 'spell', 'json', 'code', 'trap', 'image'];
test('la série posée correspond à ce qui est annoncé', () => {
  assert.equal(plan(['speed'], false, 1, skills).length, 6);
  assert.equal(plan(['skills'], true, 1, skills).length, 3);
  assert.equal(plan(['heat'], false, 1, skills).length, 27);
  const both = plan(['speed', 'skills', 'versions'], false, 2, skills);
  assert.equal(both.filter((j) => j.model === 0).length, both.filter((j) => j.model === 1).length);
  // Le second modèle ne se charge qu'une fois : ses questions se suivent.
  assert.deepEqual(both.map((j) => j.model), [...both.map((j) => j.model)].sort());
  assert.equal(plan(['speed', 'versions'], false, 1, skills).filter((j) => j.model === 1).length, 0);
});
test('moyenne, étendue et temps restant', () => {
  assert.deepEqual(stats([10, 20, 30]), { mean: 20, min: 10, max: 30 });
  assert.equal(stats([]), undefined);
  assert.equal(remaining([4], 10), undefined);
  assert.equal(remaining([4, 6], 10), 50);
});
test('des réponses identiques à la ponctuation près comptent pour une', () => {
  assert.equal(distinct(['Le Chat Noir', 'le chat noir.', '« Le Chat Noir »', 'Café Miaou']), 2);
});
test('deux versions d’un même modèle se reconnaissent', () => {
  const ids = ['hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M', 'hf.co/unsloth/Qwen3.5-4B-GGUF:Q8_0', 'Qwen3.5-4B-UD-IQ3_XXS-00001-of-00002.gguf', 'qwen3.5-4b'];
  assert.equal(new Set(ids.map(baseName)).size, 1);
  assert.notEqual(baseName('Qwen3.5-9B-Q4_K_M'), baseName('Qwen3.5-4B-Q4_K_M'));
  const list = [...ids.slice(0, 2), 'gemma-4-12b'].map((id) => ({ id, name: id }));
  assert.deepEqual(siblings(list, list[0]).map((m) => m.id), [ids[1]]);
});
test('un modèle Ollama « cloud » n’est pas local', () => { assert.ok(remote('gpt-oss:120b-cloud')); assert.ok(!remote('qwen3.5:9b')); });
test('chaque relecture commence autrement, avec le même code caché', () => {
  assert.notEqual(haystack('fr', 1).slice(0, 30), haystack('fr', 2).slice(0, 30));
  assert.equal(haystack('en', 3).split('ZEBRE-4187').length, 2);
});
test('nom ou adresse Hugging Face', () => {
  for (const x of ['unsloth/Qwen3.5-9B-GGUF', ' https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/tree/main ', 'hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M', 'https://huggingface.co/unsloth/Qwen3.5-9B-GGUF?show_file_info=x']) assert.equal(repoOf(x), 'unsloth/Qwen3.5-9B-GGUF');
  for (const x of ['qwen', 'a/b;rm -rf ~', 'a/$(x)', '../../etc', '']) assert.equal(repoOf(x), null, x);
});
test('les fichiers d’un repo sont regroupés par version', () => {
  const f = (rfilename: string, size = 10) => ({ rfilename, size });
  const r = readRepo({ id: 'x/Truc-30B-A3B-GGUF', pipeline_tag: 'image-text-to-text', siblings: [f('Q8_0/Truc-Q8_0-00001-of-00002.gguf', 30), f('Q8_0/Truc-Q8_0-00002-of-00002.gguf', 30), f('Truc-UD-IQ3_XXS.gguf', 20), f('mmproj-F16.gguf'), f('MTP/mtp-Truc-Q8_0.gguf'), f('README.md'), f('Truc-Q4_K_M$(x).gguf')] });
  assert.deepEqual(r.versions.map((v) => [v.tag, v.parts, v.build.files.reduce((s, y) => s + y.bytes, 0)]), [['Q8_0', 2, 60], ['UD-IQ3_XXS', 1, 20]]);
  assert.ok(r.vision && r.moe && r.text);
  assert.ok(!readRepo({ id: 'x/y', pipeline_tag: 'text-to-image' }).text);
});
test('une couleur par famille, gris pour le reste', () => {
  assert.equal(family('Qwen3-VL 8B'), 'qwen'); assert.equal(family('Nemotron Cascade-3 30B Heretic'), 'nemotron');
  assert.equal(tint('Gemma 4 12B'), 'var(--f-gemma)'); assert.equal(tint('Gemma 4 12B', false), 'var(--f-away)'); assert.equal(tint('Laya'), 'var(--f-away)');
});
test('les priorités proposent des modèles qui passent, et dans le bon ordre', () => {
  const models = JSON.parse(readFileSync(new URL('../../content/models.json', import.meta.url), 'utf8')).models as Model[];
  for (const pc of [{ kind: 'nvidia', vram: 8, ram: 16 }, { kind: 'nvidia', vram: 24, ram: 64 }, { kind: 'none', vram: 0, ram: 16 }, { kind: 'mac', vram: 0, ram: 32 }] as Pc[]) for (const use of ['chat', 'work', 'see']) {
    const [a, , c] = (['fast', 'balanced', 'quality'] as const).map((w) => shortlist(models, use, pc, w));
    if (!a.main || !c.main) continue;
    assert.ok(total(a.main.build) <= total(c.main.build), `${use} ${JSON.stringify(pc)}`);
    for (const o of [a, c]) {
      const shown = [o.main, o.light, o.other].filter((x) => !!x);
      assert.equal(new Set(shown.map((x) => x.model.id)).size, shown.length);
      if (GOOD.includes(o.main!.fit)) assert.ok(!o.main!.model.advanced);
    }
  }
});
