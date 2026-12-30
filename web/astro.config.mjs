// SPDX-License-Identifier: AGPL-3.0-only
import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://marre.github.io',
  base: '/yesterink',
  output: 'static',
  publicDir: './.public',
  build: { format: 'preserve' },
});
