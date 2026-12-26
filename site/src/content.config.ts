import { defineCollection } from 'astro:content';
import { file, glob } from 'astro/loaders';
import { z } from 'astro/zod';

const t = z.object({ fr: z.string().min(1), en: z.string().min(1) });
const day = z.string().regex(/^\d{4}-\d{2}-\d{2}$/);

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
  vram_mib: z.number().nonnegative().optional(),
  recalled: z.boolean().optional(),
  recall_note: t.optional(),
}).strict();

const tests = defineCollection({
  loader: glob({ pattern: '*/data.json', base: '../content/tests', generateId: ({ entry }) => entry.split('/')[0] }),
  schema: z.object({
    slug: z.string(),
    draft: z.boolean().default(false),
    kind: z.enum(['model', 'method']),
    order: z.number(),
    date: day,
    verdict: z.enum(['keep', 'niche', 'skip', 'finding']),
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
    kind: z.enum(['model', 'engine', 'tool', 'paper']), url: z.url(), why: t, slug: z.string().optional(),
  }).strict(),
});

const glossary = defineCollection({
  loader: file('../content/glossary.json', {
    parser: (text) => Object.entries(JSON.parse(text)).map(([id, v], order) => ({ id, order, ...(v as object) })),
  }),
  schema: z.object({ id: z.string(), order: z.number(), name: t, short: t, explain: t }).strict(),
});

export const collections = { tests, texts, watch, glossary };
