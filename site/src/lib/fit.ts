// Dit si un modèle peut tourner sur un PC, à partir de la taille de ses fichiers. Aucune vitesse n'est estimée ici.
export type Pc = { kind: 'nvidia' | 'other' | 'mac' | 'none'; vram: number; ram: number };
export type Fit = 'tested' | 'fits' | 'shared' | 'cpu' | 'slow' | 'no';
export interface Sized {
  use: string; bytes: number[]; moe?: boolean; cpu?: boolean; tested?: { vram: number; ram: number };
}

export const GIB = 1024 ** 3;
export const SYSTEM_RAM = 4; // Go laissés au système et aux autres applications
export const MAC_SHARE = 0.75; // part de la mémoire d'un Mac qu'on laisse au modèle
export const RANK: Fit[] = ['tested', 'fits', 'shared', 'cpu', 'slow', 'no'];

/** L'image et la vidéo chargent leurs fichiers l'un après l'autre ; le texte charge tout ensemble. */
export const staged = (m: Sized) => m.use === 'draw' || m.use === 'film';
/** Go libres à prévoir pendant le travail, en plus des fichiers. */
export const margin = (m: Sized) => (m.use === 'film' ? 4 : m.use === 'draw' ? 2 : m.bytes.reduce((a, b) => a + b, 0) < GIB ? 0.5 : 1.5);
export const total = (m: Sized) => m.bytes.reduce((a, b) => a + b, 0) / GIB;
export const atOnce = (m: Sized) => (staged(m) ? Math.max(...m.bytes) / GIB : total(m));

/** Mémoire rapide (carte graphique) et mémoire ordinaire utilisables. */
export function memory(pc: Pc) {
  if (pc.kind === 'mac') return { fast: pc.ram * MAC_SHARE, host: 0 };
  return { fast: pc.kind === 'none' ? 0 : pc.vram, host: Math.max(0, pc.ram - SYSTEM_RAM) };
}

export function fit(m: Sized, pc: Pc): Fit {
  const { fast, host } = memory(pc);
  const need = atOnce(m) + margin(m);
  const room = fast + host;
  if (m.tested && pc.ram >= m.tested.ram && (m.tested.vram === 0 ? pc.kind !== 'mac' : pc.kind === 'nvidia' && pc.vram >= m.tested.vram)) return 'tested';
  if (fast >= need && room >= total(m)) return 'fits';
  if (staged(m)) return fast > 0 && room >= total(m) + margin(m) ? 'slow' : 'no';
  if (room < need) return 'no';
  if (m.moe) return fast >= 6 ? 'shared' : 'slow';
  return m.cpu ? 'cpu' : 'slow';
}
