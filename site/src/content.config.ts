import { defineCollection } from 'astro:content';
import { file, glob } from 'astro/loaders';
import { z } from 'astro/zod';

const t = z.object({ fr: z.string().min(1), en: z.string().min(1) });
const day = z.string().regex(/^\d{4}-\d{2}-\d{2}$/);

const domain = z.enum(['text', 'image', 'video', 'audio', '3d', 'decision']);

// Une mesure sans source est refusée : soit un pointeur vers content/raw, soit une note explicite.
const source = z.union([
  z.object({ raw: z.string(), paths: z.record(z.string(), z.array(z.string()).min(1)) }).strict(),
  z.object({ note: t }).strict(),
]);

const measure = z.object({
  id: z.string(),
  label: t,
  engine: z.string().min(1),
  config: z.string().min(1),
  date: day,
  source,
  gen_tok_s: z.number().positive().optional(),
  prefill_tok_s: z.number().positive().optional(),
  prompt_tokens: z.number().int().positive().optional(),
  gen_tokens: z.number().int().positive().optional(),
  elapsed_s: z.number().positive().optional(),
  latency_ms: z.number().positive().optional(),
  acc_pct: z.number().min(0).max(100).optional(), // bonnes réponses, pour 100 questions
  audio_s: z.number().positive().optional(), // durée de l'enregistrement transcrit
  wer_pct: z.number().nonnegative().optional(), // mots faux, oubliés ou ajoutés, pour 100 mots
  vram_mib: z.number().nonnegative().optional(),
  recalled: z.boolean().optional(),
  recall_note: t.optional(),
}).strict();

const tests = defineCollection({
  loader: glob({ pattern: '*/data.json', base: '../content/tests', generateId: ({ entry }) => entry.split('/')[0] }),
  schema: z.object({
    slug: z.string(),
    draft: z.boolean().default(false),
    kind: z.enum(['model', 'engine', 'experience']), // les deux premiers sont des tests, le dernier ce qu'on a construit ou essayé
    order: z.number(),
    date: day,
    verdict: z.enum(['keep', 'niche', 'skip', 'finding', 'works', 'wip']),
    domain: z.array(domain).min(1),
    related: z.array(z.string()).default([]), // fiches utilisées ou prolongées ; le lien s'affiche dans les deux sens
    uncensored: z.boolean(),
    title: t,
    use: t,
    summary: t,
    model: z.object({
      publisher: t, repo: z.string(), params: t, quant: z.string(), license: z.string(), size_gib: z.number().positive(),
    }).nullable(),
    glossary: z.array(z.string()),
    measures: z.array(measure).min(1),
    headline: z.string().nullable(),
    refusals: z.array(z.object({
      label: t, refused: z.number().int(), total: z.number().int().positive(), gen_tok_s: z.number().positive(), date: day, source,
    }).strict()),
    lab_id: z.string().nullable(),
    command: z.string().optional(),
    gallery: z.array(z.object({ image: z.string(), status: z.enum(['pass', 'partial', 'fail']), caption: t })).default([]),
    sources: z.array(z.object({ label: z.string(), url: z.url() })),
  }).strict(),
});

const texts = defineCollection({
  loader: glob({ pattern: '*/{fr,en}.md', base: '../content/tests', generateId: ({ entry }) => entry.replace(/\.md$/, '') }),
});

const watch = defineCollection({
  loader: file('../content/watch.json', {
    parser: (text) => JSON.parse(text).map((e: { url: string }, order: number) => ({ id: e.url, order, ...e })),
  }),
  schema: z.object({
    id: z.string(), order: z.number(), status: z.enum(['to-test', 'tested', 'dismissed']), added: day, title: z.string(),
    kind: z.enum(['model', 'engine', 'tool', 'paper']),
    domain, url: z.url(), why: t, slug: z.string().optional(),
  }).strict(),
});

const news = defineCollection({
  loader: file('../content/news.json', {
    parser: (text) => JSON.parse(text).map((e: { url: string }, order: number) => ({ id: e.url, order, ...e })),
  }),
  schema: z.object({
    id: z.string(), order: z.number(), date: day, added: day, section: z.enum(['models', 'speed', 'tools', 'media', 'research']),
    title: t, summary: t, source: z.string().min(1), url: z.url(), lead: z.boolean().optional(),
  }).strict(),
});

const sources = defineCollection({
  loader: file('../content/sources.json', {
    parser: (text) => JSON.parse(text).sources.map((e: { url: string }, order: number) => ({ id: e.url, order, ...e })),
  }),
  schema: z.object({
    id: z.string(), order: z.number(), name: t, url: z.url(), feed: z.url().optional(), why: t,
    theme: z.enum(['start', 'models', 'engines', 'media', 'decision', 'analysis', 'community']),
    channel: z.enum(['blog', 'hub', 'leaderboard', 'github', 'x', 'reddit', 'community', 'paper']),
    origin: z.enum(['official', 'independent', 'community']), level: z.enum(['beginner', 'all', 'advanced']),
    lang: z.enum(['fr', 'en']), proof: z.url().optional(),
  }).strict().refine((s) => s.channel !== 'x' || s.proof, 'Un compte X doit avoir une preuve (proof) de son identité'),
});

const models = defineCollection({
  loader: file('../content/models.json', {
    parser: (text) => JSON.parse(text).models.map((m: object, order: number) => ({ order, ...m })),
  }),
  schema: z.object({
    id: z.string(), order: z.number(), use: z.enum(['chat', 'work', 'see', 'draw', 'film', 'listen', 'speak', 'sort']),
    name: z.string(), license: z.string(), why: t, moe: z.boolean().optional(), cpu: z.boolean().optional(),
    advanced: z.boolean().optional(), test: z.string().optional(), measure: z.string().optional(), template: z.string().optional(),
    arena: z.string().optional(), // nom exact dans content/raw/externe-lmarena.json
    // Du plus complet au plus léger : la page prend le premier qui passe à l'aise.
    builds: z.array(z.object({
      files: z.array(z.object({ repo: z.string(), path: z.string(), bytes: z.number().int().positive() }).strict()).min(1),
      tag: z.string().optional(), default: z.boolean().optional(), squeezed: z.boolean().optional(),
      tested: z.object({ vram: z.number(), ram: z.number() }).strict().optional(),
      claimed: z.object({ vram: z.number(), by: z.string(), url: z.url() }).strict().optional(),
    }).strict()).min(1),
  }).strict().refine((m) => !m.test === !m.builds.some((b) => b.tested), 'Un modèle « testé » doit avoir une fiche, et inversement'),
});

const glossary = defineCollection({
  loader: file('../content/glossary.json', {
    parser: (text) => Object.entries(JSON.parse(text)).map(([id, v], order) => ({ id, order, ...(v as object) })),
  }),
  schema: z.object({ id: z.string(), order: z.number(), name: t, short: t, explain: t }).strict(),
});

export const collections = { tests, texts, watch, news, sources, models, glossary };
