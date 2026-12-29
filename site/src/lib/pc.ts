// Lit et remplit la phrase « J'ai un PC... » (components/PcForm.astro). Tout reste dans la page.
import type { Os, Pc } from './fit';
import type { GuideText } from './guide-text';
import { GPUS, readRenderer, type Found } from './gpus';

/** Nom de la carte donné par WebGL. */
function renderer(): string {
  try {
    const gl = document.createElement('canvas').getContext('webgl', { powerPreference: 'high-performance' });
    if (!gl) return '';
    const info = gl.getExtension('WEBGL_debug_renderer_info');
    const name = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER) || '');
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    return name;
  } catch { return ''; }
}

export function pcForm(form: HTMLFormElement, g: GuideText) {
  const field = (n: string) => form.elements.namedItem(n) as HTMLSelectElement;
  const q = (s: string) => form.querySelector<HTMLElement>(s)!;
  const has = (sel: HTMLSelectElement, v: string) => [...sel.options].some((o) => o.value === v);

  /** Remplit la phrase d'après le navigateur, et dit au visiteur ce qu'il doit vérifier. */
  function detect(): string {
    const ua = navigator.userAgent;
    if (/Android|iPhone|iPad|Mobile/i.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)) return g.phone;
    const found: Found = readRenderer(renderer());
    const os: Os = /Windows/.test(ua) ? 'windows' : /Mac/.test(ua) ? 'mac' : 'linux';
    field('os').value = os;
    const ram = (navigator as { deviceMemory?: number }).deviceMemory;
    if (ram && has(field('ram'), String(ram))) field('ram').value = String(ram);
    if (os === 'mac') return `${g.found} ${g.askRam}`;
    if (!found || found.kind === 'mac') return g.example;
    if (found.kind === 'gpu') {
      field('gpu').value = found.gpu.name;
      versions(true);
      return `${g.found} ${found.gpu.vram.length > 1 ? g.askVram : g.askRam}`;
    }
    field('gpu').value = found.kind === 'brand' ? found.brand : 'none';
    versions();
    return `${g.found} ${found.kind === 'brand' ? g.askVram : g.askRam}`;
  }
  /** Ne propose que les mémoires qui existent pour la carte choisie. */
  function versions(common = false) {
    const gpu = GPUS.find((x) => x.name === field('gpu').value), sel = field('vram');
    for (const o of sel.options) { const off = !!gpu && !gpu.vram.includes(Number(o.value)); o.hidden = off; o.disabled = off; }
    if (gpu && (common || !gpu.vram.includes(Number(sel.value)))) sel.value = String(gpu.vram[0]);
  }

  function read(): { pc: Pc; os: Os } {
    const gpu = field('gpu').value, mac = field('os').value === 'mac';
    const kind = mac ? 'mac' : gpu === 'none' ? 'none' : (GPUS.find((x) => x.name === gpu)?.kind ?? (gpu as 'nvidia' | 'other'));
    q('[data-card]').hidden = mac;
    q('[data-vram]').hidden = gpu === 'none';
    q('[data-with]').textContent = mac ? g.withMem : gpu === 'none' ? ',' : g.withCard;
    q('[data-of]').textContent = mac ? g.ofMem : g.ofRam;
    return { os: field('os').value as Os, pc: { kind, vram: Number(field('vram').value), ram: Number(field('ram').value) } };
  }
  /** Le PC dans l'adresse de la page, pour la garder ou passer à une autre page. */
  function params(): URLSearchParams {
    const { os, pc } = read(), p = new URLSearchParams({ os, ram: String(pc.ram) });
    if (os !== 'mac') { p.set('gpu', field('gpu').value); if (pc.kind !== 'none') p.set('vram', String(pc.vram)); }
    return p;
  }
  function load(asked: URLSearchParams): boolean {
    if (!asked.has('os')) return false;
    for (const n of ['os', 'gpu', 'ram']) { const v = asked.get(n); if (v && has(field(n), v)) field(n).value = v; }
    versions();
    const v = asked.get('vram'), opt = v && [...field('vram').options].find((o) => o.value === v && !o.disabled);
    if (opt) field('vram').value = v;
    return true;
  }
  return { detect, versions, read, params, load };
}
