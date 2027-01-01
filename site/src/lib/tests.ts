import { getCollection, type CollectionEntry } from 'astro:content';
import lmarena from '../../../content/raw/externe-lmarena.json';
import { audioTime, num, span, tidy, ui, type Lang } from './i18n';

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
  const slugs = new Set(entries.map((e) => e.id));
  for (const e of entries) for (const r of e.data.related) if (!slugs.has(r)) throw new Error(`Fiche ${e.id} : lien vers une fiche inconnue (${r})`);
  return entries.map((e) => ({ ...e.data, ...tidy({ title: e.data.title, summary: e.data.summary, gallery: e.data.gallery, measures: e.data.measures }) })).sort((a, b) => a.order - b.order);
}

export const headline = (t: Test) => t.measures.find((m) => m.id === t.headline);
/** Le chiffre qui résume une mesure, avec son unité. */
export const figure = (lang: Lang, h: Test['measures'][number]) => {
  const t = ui[lang];
  if (h.gen_tok_s) return `${num(lang, h.gen_tok_s, 1)} ${t.tokS}`;
  if (h.latency_ms && h.audio_s) return audioTime(lang, h.latency_ms, h.audio_s);
  if (h.acc_pct) return `${num(lang, h.acc_pct, 1)}${lang === 'fr' ? ' ' : ''}% ${t.accOf}`;
  return h.elapsed_s ? span(lang, h.elapsed_s) : `${num(lang, h.latency_ms!)} ${t.perAnswer}`;
};
/** Les fiches reliées, dans les deux sens. */
export const linked = (all: Test[], x: Test) => all.filter((y) => x.related.includes(y.slug) || y.related.includes(x.slug));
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
  const boards: Record<string, { board: string; url: string; models: Record<string, { rating: number }> }> = lmarena.boards;
  return (await getCollection('models')).map((m) => tidy(m.data)).sort((a, b) => a.order - b.order).map(({ arena, ...m }) => {
    if (!arena) return m;
    const b = boards[m.use], r = b?.models[arena];
    if (!r) throw new Error(`models.json : ${arena} absent du classement ${m.use}`);
    return { ...m, points: { board: b.board, url: b.url, rating: r.rating } };
  });
}
