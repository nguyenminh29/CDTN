import { realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { defineConfig, loadEnv } from 'vite';

// Keep one physical root across the Windows C: -> D: workspace junction.
const root = realpathSync(fileURLToPath(new URL('.', import.meta.url)));
const envDir = resolve(root, '..');

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, envDir, '');
  return {
    root, envDir,
    server: {
      host: '127.0.0.1', port: 5173, strictPort: true,
      proxy: { '/health': { target: env.HELPDESK_API_TARGET || 'http://127.0.0.1:8000' } },
    },
    preview: { host: '127.0.0.1', port: 4173, strictPort: true },
  };
});
