// SPDX-License-Identifier: AGPL-3.0-only
// Copy only completed data into Astro's public directory. Never copy old HTML.
import { readFile, mkdir, copyFile, rm } from 'node:fs/promises';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const source = resolve(process.env.YESTERINK_ARCHIVE_DIR ?? fileURLToPath(new URL('../../site/', import.meta.url)));
const target = fileURLToPath(new URL('../.public/', import.meta.url));
const archive = JSON.parse(await readFile(resolve(source, 'archive.json'), 'utf8'));
await rm(target, { recursive: true, force: true });
await mkdir(target, { recursive: true });

async function copy(path) {
  const dest = resolve(target, path);
  await mkdir(dirname(dest), { recursive: true });
  await copyFile(resolve(source, path), dest);
}

await copy('archive.json');
if (archive.length) {
  for (const path of ['latest.bin', 'latest.png', 'latest.json']) await copy(path);
}
for (const edition of archive) {
  const id = edition.manifest.edition_id ?? edition.manifest.preview.split('/')[1];
  if (!/^\d{4}-\d{2}-\d{2}(?:--\d{8}T\d{12}Z)?$/.test(id)) throw new Error('Invalid edition ID: ' + id);
  for (const file of ['art.png', 'frame.bin', 'edition.json', 'prompt.txt']) {
    await copy('editions/' + id + '/' + file);
  }
}
