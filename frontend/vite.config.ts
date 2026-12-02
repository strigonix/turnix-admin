import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vite';
import { precompress } from './precompress.ts';

export default defineConfig({
  plugins: [tailwindcss(), svelte(), precompress()],
  build: { minify: 'oxc', cssMinify: 'lightningcss' },
  server: {
    proxy: {
      '/api': {
        target: process.env.TURNIX_ADMIN_DEV_API ?? 'http://127.0.0.1:8010',
        changeOrigin: true,
      },
    },
  },
});
