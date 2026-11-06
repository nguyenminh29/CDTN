import { realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { build } from 'vite';

// The workspace is a Windows junction (C: -> D:). Use one physical root so
// Rollup does not treat the HTML entry as an absolute emitted asset filename.
const root = realpathSync(fileURLToPath(new URL('../environment-smoke/', import.meta.url)));
await build({ root, build: { outDir: join(root, '.smoke-dist') } });
