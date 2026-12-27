// Nom de carte graphique -> mémoire possible, en Go. Un navigateur donne le nom, jamais la mémoire.
// Plusieurs valeurs : la carte existe en plusieurs versions, on demande laquelle. La plus courante d'abord.
type Brand = 'nvidia' | 'other';
const T: [Brand, string, string][] = [
  ['nvidia', 'GeForce RTX 50', 'RTX 5090:32|RTX 5080:16|RTX 5070 Ti:16|RTX 5070:12|RTX 5060 Ti:16,8|RTX 5060:8|RTX 5050:8'],
  ['nvidia', 'GeForce RTX 50 (portable)', 'RTX 5090 Laptop:24|RTX 5080 Laptop:16|RTX 5070 Ti Laptop:12|RTX 5070 Laptop:8|RTX 5060 Laptop:8|RTX 5050 Laptop:8'],
  ['nvidia', 'GeForce RTX 40', 'RTX 4090:24|RTX 4080 SUPER:16|RTX 4080:16|RTX 4070 Ti SUPER:16|RTX 4070 Ti:12|RTX 4070 SUPER:12|RTX 4070:12|RTX 4060 Ti:8,16|RTX 4060:8'],
  ['nvidia', 'GeForce RTX 40 (portable)', 'RTX 4090 Laptop:16|RTX 4080 Laptop:12|RTX 4070 Laptop:8|RTX 4060 Laptop:8|RTX 4050 Laptop:6'],
  ['nvidia', 'GeForce RTX 30', 'RTX 3090 Ti:24|RTX 3090:24|RTX 3080 Ti:12|RTX 3080:10,12|RTX 3070 Ti:8|RTX 3070:8|RTX 3060 Ti:8|RTX 3060:12,8|RTX 3050:8,6'],
  ['nvidia', 'GeForce RTX 30 (portable)', 'RTX 3080 Ti Laptop:16|RTX 3080 Laptop:8,16|RTX 3070 Ti Laptop:8|RTX 3070 Laptop:8|RTX 3060 Laptop:6|RTX 3050 Ti Laptop:4|RTX 3050 Laptop:4,6'],
  ['nvidia', 'GeForce RTX 20 et GTX', 'RTX 2080 Ti:11|RTX 2080 SUPER:8|RTX 2080:8|RTX 2070 SUPER:8|RTX 2070:8|RTX 2060 SUPER:8|RTX 2060:6,12|GTX 1660 Ti:6|GTX 1660 SUPER:6|GTX 1660:6|GTX 1650 SUPER:4|GTX 1650:4|GTX 1080 Ti:11|GTX 1080:8|GTX 1070 Ti:8|GTX 1070:8|GTX 1060:6,3|GTX 1050 Ti:4'],
  ['other', 'AMD Radeon RX 9000 et 7000', 'RX 9070 XT:16|RX 9070:16|RX 9060 XT:16,8|RX 7900 XTX:24|RX 7900 XT:20|RX 7900 GRE:16|RX 7800 XT:16|RX 7700 XT:12|RX 7600 XT:16|RX 7600:8'],
  ['other', 'AMD Radeon RX 6000 et 5000', 'RX 6950 XT:16|RX 6900 XT:16|RX 6800 XT:16|RX 6800:16|RX 6750 XT:12|RX 6700 XT:12|RX 6650 XT:8|RX 6600 XT:8|RX 6600:8|RX 6500 XT:4,8|RX 5700 XT:8|RX 5700:8|RX 5600 XT:6'],
  ['other', 'Intel Arc', 'Arc B580:12|Arc B570:10|Arc A770:16,8|Arc A750:8|Arc A580:8|Arc A380:6'],
];
export interface Gpu { name: string; kind: Brand; vram: number[] }
export const FAMILIES = T.map(([kind, family, list]) => ({
  family,
  gpus: list.split('|').map((x): Gpu => { const [name, v] = x.split(':'); return { name, kind, vram: v.split(',').map(Number) }; }),
}));
export const GPUS = FAMILIES.flatMap((f) => f.gpus);
export const VRAM_CHOICES = [4, 6, 8, 10, 11, 12, 16, 20, 24, 32, 48];

export type Found = { kind: 'gpu'; gpu: Gpu } | { kind: 'brand'; brand: Brand } | { kind: 'mac' } | { kind: 'none' } | null;

/** Lit la chaîne « renderer » de WebGL, du genre « ANGLE (NVIDIA, NVIDIA GeForce RTX 4070 SUPER (0x2783) Direct3D11...) ». */
export function readRenderer(text: string): Found {
  if (!text) return null;
  if (/apple/i.test(text)) return { kind: 'mac' };
  // Firefox ne donne qu'une carte ressemblante : on garde la marque, pas le modèle.
  const vague = /or similar/i.test(text);
  const flat = text.replace(/\(tm\)|\(r\)|®|™/gi, ' ').replace(/[^a-z0-9]+/gi, ' ').toLowerCase();
  const laptop = /\blaptop\b|\bmobile\b|\bmax q\b/.test(flat);
  if (!vague) {
    const words = ` ${flat.replace(/\b(rtx|gtx|rx|arc) ?(?=[ab]?\d)/g, '$1 ').replace(/(\d{4})(ti|xtx|xt|gre)\b/g, '$1 $2')} `;
    // Le nom le plus long d'abord : « 4070 Ti SUPER » avant « 4070 ».
    const hit = [...GPUS].sort((a, b) => b.name.length - a.name.length)
      .find((g) => / laptop$/i.test(g.name) === (laptop && g.kind === 'nvidia') && words.includes(` ${g.name.replace(/ laptop$/i, '').toLowerCase()} `));
    if (hit) return { kind: 'gpu', gpu: hit };
  }
  if (/nvidia|geforce|quadro/.test(flat)) return { kind: 'brand', brand: 'nvidia' };
  if (/radeon rx|\barc [ab]\d/.test(flat)) return { kind: 'brand', brand: 'other' };
  if (/swiftshader|llvmpipe|basic render|software/.test(flat)) return null;
  if (/intel|radeon|amd|adreno|mali|uhd|iris/.test(flat)) return vague ? null : { kind: 'none' };
  return null;
}
