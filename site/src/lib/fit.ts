// Dit si un modèle peut tourner sur un PC, puis choisit les options à montrer. Aucune vitesse n'est estimée ici.
export type Kind = 'nvidia' | 'other' | 'mac' | 'none';
export type Os = 'windows' | 'mac' | 'linux';
export interface Pc { kind: Kind; vram: number; ram: number }
export type Fit = 'tested' | 'fits' | 'claimed' | 'shared' | 'cpu' | 'slow' | 'no';
export interface Build {
  files: { repo: string; path: string; bytes: number }[]; tag?: string; default?: boolean;
  squeezed?: boolean; // moins de 4 bits par poids, sans mesure publiée montrant que la qualité tient : jamais conseillé en premier s'il y a mieux
  tested?: { vram: number; ram: number }; claimed?: { vram: number; by: string; url: string };
}
export interface Model { id: string; use: string; name: string; moe?: boolean; cpu?: boolean; advanced?: boolean; builds: Build[] }

export const GIB = 1024 ** 3;
export const SYSTEM_RAM = 4; // Go laissés au système et aux autres applications
export const MAC_SHARE = 0.75; // part de la mémoire d'un Mac qu'on laisse au modèle
export const MOE_FLOOR = 0.35; // un « mélange d'experts » reste à l'aise si la carte contient au moins cette part de lui
export const GOOD: Fit[] = ['tested', 'fits', 'claimed', 'shared', 'cpu'];

/** L'image et la vidéo chargent leurs fichiers l'un après l'autre ; le texte charge tout ensemble. */
export const staged = (use: string) => use === 'draw' || use === 'film';
export const total = (b: Build) => b.files.reduce((s, f) => s + f.bytes, 0) / GIB;
export const atOnce = (use: string, b: Build) => (staged(use) ? Math.max(...b.files.map((f) => f.bytes)) / GIB : total(b));
/** Go libres à prévoir pendant le travail, en plus des fichiers. */
export const margin = (use: string, b: Build) => (use === 'film' ? 4 : use === 'draw' ? 2 : total(b) < 1 ? 0.5 : 1.5);

/** Mémoire rapide (carte graphique) et mémoire ordinaire utilisables. */
export function memory(pc: Pc) {
  if (pc.kind === 'mac') return { fast: pc.ram * MAC_SHARE, host: 0 };
  return { fast: pc.kind === 'none' ? 0 : pc.vram, host: Math.max(0, pc.ram - SYSTEM_RAM) };
}

export function fit(m: Pick<Model, 'use' | 'moe' | 'cpu'>, b: Build, pc: Pc): Fit {
  const { fast, host } = memory(pc);
  const room = fast + host, need = atOnce(m.use, b) + margin(m.use, b), all = total(b);
  const t = b.tested;
  if (t && pc.ram >= t.ram && (t.vram === 0 ? pc.kind !== 'mac' : pc.kind === 'nvidia' && pc.vram >= t.vram)) return 'tested';
  if (fast >= need && room >= all) return 'fits';
  if (b.claimed && pc.kind !== 'none' && fast >= b.claimed.vram && room >= all) return 'claimed';
  if (staged(m.use)) return fast > 0 && room >= all + margin(m.use, b) ? 'slow' : 'no';
  if (room < need) return 'no';
  if (m.moe) return fast >= all * MOE_FLOOR ? 'shared' : 'slow';
  return m.cpu ? 'cpu' : 'slow';
}

export interface Choice { model: Model; build: Build; fit: Fit }
/** Assez de marge pour le conseiller en premier : pas trop hors de la carte, et de la mémoire libre à côté. */
function comfortable(c: Choice, pc: Pc): boolean {
  if (c.fit !== 'shared') return GOOD.includes(c.fit);
  const { fast, host } = memory(pc), all = total(c.build);
  return fast >= all * 0.55 && all + margin(c.model.use, c.build) <= (fast + host) * 0.7;
}
/** La meilleure version d'un modèle pour ce PC : la plus complète qui passe à l'aise, sinon la plus légère qui passe. */
export function best(m: Model, pc: Pc): Choice {
  const all = m.builds.map((build) => ({ model: m, build, fit: fit(m, build, pc) }));
  const good = all.filter((c) => GOOD.includes(c.fit));
  return good.find((c) => comfortable(c, pc)) ?? good.at(-1) ?? all[all.length - 1];
}

export interface Options { main?: Choice; light?: Choice; other?: Choice; rest: Choice[] }
/** Les modèles arrivent du mieux au moins bien classé pour l'usage donné (classements publics). Nos tests servent de preuve, pas de critère de choix. */
export function options(models: Model[], use: string, pc: Pc): Options {
  const all = models.filter((m) => m.use === use).map((m) => best(m, pc));
  const good = all.filter((c) => GOOD.includes(c.fit));
  const slow = all.filter((c) => c.fit === 'slow').sort((a, b) => total(a.build) - total(b.build));
  const simple = good.filter((c) => !c.model.advanced), sound = (c: Choice) => comfortable(c, pc) && !c.build.squeezed;
  const main = simple.find(sound) ?? simple.find((c) => comfortable(c, pc)) ?? simple[0] ?? slow.find((c) => !c.model.advanced);
  if (!main) return { rest: all };
  const left = good.filter((c) => c !== main), smaller = (c: Choice) => total(c.build) < total(main.build) * 0.7;
  const light = left.find((c) => smaller(c) && sound(c)) ?? left.find(smaller);
  const other = left.find((c) => c !== light && comfortable(c, pc)) ?? left.find((c) => c !== light) ?? slow.find((c) => c !== main);
  const shown = [main, light, other];
  return { main, light, other, rest: all.filter((c) => !shown.includes(c)) };
}
export type Priority = 'fast' | 'balanced' | 'quality';
/** Trois propositions pour la page Tester. On ne prédit aucune vitesse : « rapide » veut dire que le modèle laisse de la mémoire libre. */
export function shortlist(models: Model[], use: string, pc: Pc, want: Priority): Options {
  const list = models.filter((m) => !m.advanced), base = options(list, use, pc);
  if (want === 'balanced' || !base.main) return base;
  const good = list.filter((m) => m.use === use).map((m) => best(m, pc)).filter((c) => GOOD.includes(c.fit)).sort((a, b) => total(b.build) - total(a.build));
  if (!good.length) return base;
  const { fast, host } = memory(pc), half = (fast || host) / 2;
  const main = want === 'quality' ? (good.find((c) => comfortable(c, pc)) ?? good[0]) : (good.find((c) => total(c.build) <= half) ?? good.at(-1)!);
  const left = good.filter((c) => c !== main), light = left.find((c) => total(c.build) < total(main.build) * 0.7);
  const other = left.find((c) => c !== light);
  return { main, light, other, rest: [...left, ...base.rest].filter((c, i, a) => c !== light && c !== other && c.model !== main.model && a.findIndex((x) => x.model === c.model) === i) };
}
/** Réponse courte pour un usage : oui, oui mais, non. */
export function answer(o: Options): 'yes' | 'slow' | 'no' {
  return !o.main ? 'no' : o.main.fit === 'slow' ? 'slow' : 'yes';
}
