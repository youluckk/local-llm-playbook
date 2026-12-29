import { getCollection, type CollectionEntry } from 'astro:content';
import { tidy } from './i18n';

export type Test = CollectionEntry<'tests'>['data'];
export const VRAM_GIB = 12;

export async function allTests(): Promise<Test[]> {
  const entries = await getCollection('tests', (e) => !e.data.draft);
  const texts = new Set((await getCollection('texts')).map((x) => x.id));
  for (const e of entries) {
    for (const lang of ['fr', 'en']) {
      if (!texts.has(`${e.id}/${lang}`)) throw new Error(`Fiche ${e.id} : ${lang}.md manquant`);
    }
  }
  return entries.map((e) => ({ ...e.data, ...tidy({ title: e.data.title, summary: e.data.summary, gallery: e.data.gallery, measures: e.data.measures }) })).sort((a, b) => a.order - b.order);
}

export const headline = (t: Test) => t.measures.find((m) => m.id === t.headline);
export const onCpu = (t: Test) => headline(t)?.engine.includes('CPU') ?? false;
export const longest = (t: Test) =>
  Math.max(0, ...t.measures.filter((m) => m.recalled).map((m) => m.prompt_tokens ?? 0));
export const engineName = (e: string) => e.replace(/ (b\d+|v[\d.]+)/, '');

export async function watchList() {
  return (await getCollection('watch')).map((w) => tidy(w.data)).sort((a, b) => b.added.localeCompare(a.added) || a.order - b.order);
}
/** Les nouvelles validées, la plus récente d'abord. */
export async function newsList() {
  return (await getCollection('news')).map((n) => tidy(n.data)).sort((a, b) => b.date.localeCompare(a.date) || a.order - b.order);
}
export async function glossaryList() {
  return (await getCollection('glossary')).map((g) => tidy(g.data)).sort((a, b) => a.order - b.order);
}
export async function sourceList() {
  return (await getCollection('sources')).map((s) => tidy(s.data)).sort((a, b) => a.order - b.order);
}
export async function modelList() {
  return (await getCollection('models')).map((m) => tidy(m.data)).sort((a, b) => a.order - b.order);
}
