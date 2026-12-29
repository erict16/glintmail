import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

export default defineConfig({
  plugins: [svelte()],
  define: { 'process.env.NODE_ENV': '"production"' },
  build: {
    outDir: '../app',
    emptyOutDir: false,
    target: ['safari14', 'edge90'],
    minify: 'esbuild',
    rollupOptions: {
      input: 'src/index.ts',
      preserveEntrySignatures: 'strict',
      output: {
        entryFileNames: 'components.js',
        banner: '/*! Generated from frontend/src. See components.LICENSE.txt. */'
      }
    }
  }
});
