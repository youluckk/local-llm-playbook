import { defineConfig } from 'astro/config';

export default defineConfig({
  site: process.env.SITE_URL ?? 'https://youluckk.github.io',
  base: process.env.SITE_BASE ?? '/local-llm-playbook',
  trailingSlash: 'always',
  devToolbar: { enabled: false },
  // content/ est à la racine du repo, partagé avec le labo.
  vite: { server: { fs: { allow: ['..'] } } },
});
