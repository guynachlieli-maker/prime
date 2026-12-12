// Bundles PRIME's engine for the landing page: node build.mjs (run from the repo root's node_modules).
import { build } from 'esbuild';
await build({
  entryPoints: [new URL('./src/engine-entry.ts', import.meta.url).pathname],
  bundle: true, format: 'iife', globalName: 'PrimeEngine', minify: true,
  jsx: 'automatic', target: 'es2019', legalComments: 'none',
  outfile: new URL('./prime-engine.js', import.meta.url).pathname,
});
