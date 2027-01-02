// Famille d'un modèle d'après son nom. Chaque famille garde sa couleur dans tous les graphes (--f-* dans global.css).
export const FAMILIES = { qwen: 'Qwen', gemma: 'Gemma', muse: 'Muse', nemotron: 'Nemotron', inkling: 'Inkling', mistral: 'Mistral' } as const;
export type Family = keyof typeof FAMILIES;
export function family(name: string): Family | undefined {
  const s = name.toLowerCase().replace(/ministral|devstral/, 'mistral');
  return (Object.keys(FAMILIES) as Family[]).find((f) => s.includes(f));
}
/** Gris pour ce qui ne tourne pas sur un PC, ou pour une famille sans couleur attitrée. */
export const tint = (name: string, home = true) => { const f = home && family(name); return `var(--f-${f || 'away'})`; };
