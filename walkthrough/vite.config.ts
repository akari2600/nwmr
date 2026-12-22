import { copyFileSync, existsSync, mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { defineConfig } from 'vite';

// Use the decoder distributed with the locked Three.js version.
const resolve = createRequire(import.meta.url).resolve;
const draco = dirname(resolve('three/addons/libs/draco/gltf/draco_decoder.js'));
const dest = new URL('./public/draco/', import.meta.url);
mkdirSync(dest, { recursive: true });
for (const file of ['draco_decoder.js', 'draco_decoder.wasm', 'draco_wasm_wrapper.js']) {
  copyFileSync(join(draco, file), new URL(file, dest));
}

export default defineConfig({
  define: {
    __HAS_MALL_AUDIO__: existsSync(new URL('./public/audio/disciples-loop.mp3', import.meta.url)),
  },
  base: './',
  server: {
    port: 5173,
    open: false,
  },
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 1200,
  },
});
