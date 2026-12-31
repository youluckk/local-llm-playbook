import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { cleanBase } from '../src/lib/bench.ts';
import { readRepo } from '../src/lib/hub.ts';

test('le cadre isolé n’autorise que son propre script, sans réseau', () => {
  const html = readFileSync(new URL('../public/isole.html', import.meta.url), 'utf8');
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)], policy = html.match(/Content-Security-Policy" content="([^"]+)"/)![1];
  assert.equal(scripts.length, 1);
  const hash = `sha256-${createHash('sha256').update(scripts[0][1]).digest('base64')}`;
  assert.ok(policy.includes(`'${hash}'`), `empreinte à recopier dans isole.html : ${hash}`);
  assert.match(policy, /^default-src 'none';/);
  assert.doesNotMatch(policy, /unsafe-inline|connect-src|https?:/);
});
test('le cadre isolé ne reçoit jamais les droits de la page', () => {
  const code = readFileSync(new URL('../src/lib/bench.ts', import.meta.url), 'utf8');
  assert.match(code, /setAttribute\('sandbox', 'allow-scripts'\)/);
});
test('un nom de modèle inattendu est refusé avant d’entrer dans une commande', () => {
  for (const id of ['x/y$(curl z)', 'x/y; rm -rf ~', '<img src=x>/y', '../y', undefined]) assert.throws(() => readRepo({ id, siblings: [] }), String(id));
});
test('une adresse de serveur ne garde que son origine web', () => {
  for (const x of ['javascript:alert(1)//x', 'data:text/html,x', 'file:///etc/passwd', 'http://a/"><script>', '']) assert.match(cleanBase(x) ?? 'http://rien', /^https?:\/\/[\w.-]+(:\d+)?$/, x);
  assert.equal(cleanBase('127.0.0.1:8080/v1?x=1'), 'http://127.0.0.1:8080');
});
