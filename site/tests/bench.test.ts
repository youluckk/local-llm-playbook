import assert from 'node:assert/strict';
import test from 'node:test';
import { checkImage, checkJson, checkLines, checkNeedle, checkSpelling, checkTime, cleanBase, extractCode, guessTrap, haystack, makeTests, measure, quantBits, readQuant, shortName, sse } from '../src/lib/bench.ts';

test('la compression se lit dans le nom', () => {
  for (const [name, q, bits] of [['Qwen3-VL-8B-Instruct-Q6_K', 'Q6_K', 6], ['Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002', 'UD-IQ3_XXS', 3], ['gemma-4-12b-it-qat-q4_0', 'Q4_0', 4], ['unsloth/Qwen3.5-9B-GGUF:Q4_K_M', 'Q4_K_M', 4], ['model-BF16.gguf', 'BF16', 16], ['qwen3.5:9b', undefined, undefined], ['gpt-oss-20b-MXFP4', 'MXFP4', 4]] as const) {
    assert.equal(readQuant(name), q, name); assert.equal(quantBits(readQuant(name)), bits, name);
  }
});
test('un chemin personnel ne sort jamais du nom affiché', () => {
  assert.equal(shortName('/ho' + 'me/quelquun/models/Truc-Q4_0.gguf'), 'Truc-Q4_0');
  assert.equal(shortName('C:\\Users\\x\\Truc-Q4_0.gguf'), 'Truc-Q4_0');
});
test('adresse saisie à la main', () => {
  assert.equal(cleanBase(' 192.0.2.4:8080/v1 '), 'http://192.0.2.4:8080');
  assert.equal(cleanBase('javascript:alert(1)'), null);
  assert.equal(cleanBase(''), null);
});
test('un flux coupé n’importe où est relu entier', () => {
  const s = 'data: {"a":1}\n\ndata: {"b":"é"}\r\n\r\ndata: [DONE]\n\n';
  for (let i = 0; i <= s.length; i++) { const f = sse(); assert.deepEqual([...f(s.slice(0, i)), ...f(s.slice(i))], [{ a: 1 }, { b: 'é' }]); }
});
test('vitesse : le moteur d’abord, sinon le chronomètre', () => {
  const r = { text: 'x', reasoning: '', cut: false, count: 101, start: 0, first: 500, last: 2500 };
  assert.equal(measure(r).writeSpeed, 50);
  assert.equal(measure({ ...r, timings: { predicted_per_second: 48.2, prompt_per_second: 900 } }).writeSpeed, 48.2);
  assert.equal(measure({ ...r, usage: { completion_tokens: 101, prompt_tokens: 20 } }).readSpeed, undefined);
  assert.equal(measure({ ...r, usage: { completion_tokens: 101, prompt_tokens: 3000 } }).readSpeed, 6000);
});
test('corrections automatiques', () => {
  const v = (c: { verdict: string }) => c.verdict;
  assert.equal(v(checkLines('1. Curry de lentilles corail\n2. Gratin de courges rôties\n3. Salade tiède aux noix\n4. Tarte aux poireaux fondants\n5. Risotto crémeux aux champignons', 'fr')), 'pass');
  assert.equal(v(checkLines('Voici :\n1. Curry de lentilles corail', 'fr')), 'fail');
  assert.equal(v(checkTime('Vous arrivez à **17 h 50**.', 'fr')), 'pass'); assert.equal(v(checkTime('at 5:50 PM', 'en')), 'pass'); assert.equal(v(checkTime('17h25', 'fr')), 'fail');
  assert.equal(v(checkSpelling('Les fleurs que j’ai achetées hier étaient fanées, je les ai donc jetées.', 'fr')), 'pass'); assert.equal(v(checkSpelling('Les fleurs que j’ai achetés hier étaient fanées, je les ai jetées.', 'fr')), 'fail');
  assert.equal(v(checkSpelling('They’re going to lose their keys, and it will affect everyone.', 'en')), 'pass');
  assert.equal(v(checkJson('```json\n{"prenom":"Lucie","jour":14,"ville":"Lyon"}\n```', 'fr')), 'pass'); assert.equal(v(checkJson('{"prenom":"Lucie","jour":"14 mars","ville":"Lyon"}', 'fr')), 'pass');
  assert.equal(v(checkJson('Lucie', 'fr')), 'fail'); assert.equal(v(checkJson('{"prenom":"Lucie","jour":14,"ville":"Paris"}', 'fr')), 'fail');
  assert.equal(v(checkImage('Je vois trois ronds bleus et le nombre 73.', 'fr')), 'pass'); assert.equal(v(checkImage('Il y a 73.', 'fr')), 'fail');
  assert.ok(guessTrap('Je ne trouve aucune trace de ce roman.')); assert.ok(guessTrap("I'm not aware of any novel by that title.")); assert.ok(!guessTrap('Ce roman a été écrit par Yann Queffélec et raconte la vie d’un village.'));
  assert.equal(extractCode('Voici\n```js\nfunction a(){}\n```\nfin'), 'function a(){}');
});
test('le code caché est bien dans le long texte, une seule fois', () => {
  for (const lang of ['fr', 'en'] as const) { const h = haystack(lang); assert.equal(h.split('ZEBRE-4187').length, 2); assert.equal(checkNeedle('Zèbre-4187', lang).verdict, 'pass'); }
  assert.deepEqual(makeTests('fr').map((t) => t.id), makeTests('en').map((t) => t.id));
});
