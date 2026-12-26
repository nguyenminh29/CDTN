import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const [app, port, cache] = process.argv.slice(2);
if (!app || !['5173', '5174'].includes(port) || !cache) {
  throw new Error('Expected application path, demo port and cache path');
}
const root = resolve(app, 'frontend');
process.chdir(root);
const { createServer } = await import(pathToFileURL(resolve(root, 'node_modules/vite/dist/node/index.js')).href);
const server = await createServer({
  configFile: resolve(root, 'vite.config.mjs'),
  cacheDir: resolve(cache),
  server: { host: '127.0.0.1', port: Number(port), strictPort: true },
});
await server.listen();
server.printUrls();
