import { realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { build, createServer } from 'vite';

const root = realpathSync(fileURLToPath(new URL('../', import.meta.url)));
// esbuild dependency optimizer also derives output paths from process.cwd().
process.chdir(root);
const configFile = join(root, 'vite.config.mjs');
const command = process.argv[2];
if (command === 'build') {
  await build({ configFile });
} else if (command === 'dev') {
  const server = await createServer({ configFile });
  await server.listen();
  server.printUrls();
} else {
  throw new Error('Expected dev or build');
}
