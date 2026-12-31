import { defineConfig } from 'astro/config';

export default defineConfig({
  site: process.env.SITE_URL ?? 'https://youluckk.github.io',
  base: process.env.SITE_BASE ?? '/local-llm-playbook',
  trailingSlash: 'always',
  devToolbar: { enabled: false },
  markdown: { syntaxHighlight: false }, // la coloration de code ajoute des styles que la politique de sécurité refuse
  // Politique de sécurité écrite dans chaque page : seuls nos fichiers et nos scripts, reconnus par leur empreinte, s'exécutent.
  // La page Tester ajoute l'accès réseau dont elle a besoin (Tests.astro). Le reste des en-têtes est dans deploy/nginx.conf.
  security: {
    csp: {
      directives: ["default-src 'none'", "img-src 'self' data:", "font-src 'self'", "connect-src 'self'", "frame-src 'self'", "base-uri 'none'", "form-action 'none'", "object-src 'none'"],
      scriptDirective: { resources: ["'self'"] },
      // Les attributs style="" servent aux largeurs des graphes. Ils ne peuvent pas exécuter de code.
      styleDirective: { resources: ["'self'", { resource: "'unsafe-inline'", kind: 'attribute' }] },
    },
  },
  // content/ est à la racine du repo, partagé avec le labo.
  vite: { server: { fs: { allow: ['..'] } } },
});
