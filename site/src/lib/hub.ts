// Cherche un modèle sur Hugging Face, au clic seulement. Les noms reçus finissent dans des commandes à copier : tout ce qui sort du format attendu est écarté.
import type { Build } from './fit';
import { quantBits, readQuant } from './bench.ts';

const HUB = 'https://huggingface.co';
const REPO = /^[A-Za-z0-9][\w.-]*\/[A-Za-z0-9][\w.-]*$/;
const TAG = /^[A-Za-z0-9][\w.-]*$/;
export interface Version { tag: string; bits?: number; parts: number; build: Build }
export interface Repo { id: string; name: string; versions: Version[]; vision: boolean; moe: boolean; gated: boolean; text: boolean }
export interface Hit { id: string; downloads: number }

/** Accepte « auteur/modele », « auteur/modele:Q4_K_M » ou l'adresse complète de la page. */
export function repoOf(text: string): string | null {
  const s = text.trim().replace(/^https?:\/\/(www\.)?(huggingface\.co|hf\.co)\//i, '').replace(/^hf\.co\//i, '').split(/[?#:]/)[0].split('/').slice(0, 2).join('/');
  return REPO.test(s) ? s : null;
}
/** Regroupe les fichiers GGUF par version compressée. Les fichiers annexes (vision, brouillon, étalonnage) sont mis de côté. */
export function readRepo(d: any): Repo {
  if (!REPO.test(d.id)) throw new Error('nom inattendu'); // ce nom finit dans une commande à copier
  const by = new Map<string, Version>(), files = (d.siblings ?? []) as { rfilename: string; size?: number }[];
  let vision = false;
  for (const f of files) {
    const path = f.rfilename, file = path.split('/').at(-1)!;
    if (!/\.gguf$/i.test(file)) continue;
    if (/mmproj/i.test(file)) { vision = true; continue; }
    if (/^mtp|imatrix|dflash|draft|eagle/i.test(file) || /^(mtp|draft)/i.test(path) || !f.size) continue;
    const tag = readQuant(file.replace(/-\d{5}-of-\d{5}/, ''));
    if (!tag || !TAG.test(tag)) continue;
    const v = by.get(tag) ?? { tag, bits: quantBits(tag), parts: 0, build: { tag, files: [] } };
    v.parts++; v.build.files.push({ repo: d.id, path, bytes: f.size });
    by.set(tag, v);
  }
  const size = (v: Version) => v.build.files.reduce((s, f) => s + f.bytes, 0), name = String(d.id).split('/')[1].replace(/[-_]GGUF$/i, '');
  return {
    id: d.id, name, vision, gated: !!d.gated, moe: /(^|[-_])A\d+(\.\d+)?B([-_]|$)/i.test(name),
    text: !d.pipeline_tag || /text-generation|image-text-to-text|any-to-any|conversational/.test(d.pipeline_tag),
    versions: [...by.values()].sort((a, b) => size(b) - size(a)),
  };
}
async function get(path: string) {
  const r = await fetch(`${HUB}/api/models${path}`, { signal: AbortSignal.timeout(12000), credentials: 'omit' });
  if (!r.ok) throw new Error(String(r.status));
  return r.json();
}
export const loadRepo = async (id: string) => readRepo(await get(`/${id}?blobs=true`));
export async function searchRepos(text: string): Promise<Hit[]> {
  const list = (await get(`?${new URLSearchParams({ search: text.trim().slice(0, 80), filter: 'gguf', sort: 'downloads', limit: '6' })}`)) as { id: string; downloads?: number }[];
  return list.filter((m) => REPO.test(m.id)).map((m) => ({ id: m.id, downloads: m.downloads ?? 0 }));
}
