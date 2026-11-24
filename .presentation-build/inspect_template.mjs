import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const template = String.raw`C:\Users\BUNGA SYAFILA\Downloads\Template Brone.pptx`;
const out = String.raw`D:\Git\collab-hub-v2\.presentation-build\template-preview`;
const packageRoot = String.raw`C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\node\node_modules\@oai\artifact-tool`;
const { FileBlob, PresentationFile } = await import(pathToFileURL(path.join(packageRoot, 'dist', 'artifact_tool.mjs')).href);
await fs.mkdir(out, { recursive: true });
const presentation = await PresentationFile.importPptx(await FileBlob.load(template));
console.log('slides', presentation.slides.items.length);
const inspected = await presentation.inspect({
  select: '$.slides[*]',
  include: ['id', 'index', 'layout', 'title', 'elements.id', 'elements.kind', 'elements.text', 'elements.position', 'elements.style'],
});
await fs.writeFile(path.join(out, 'inspection.ndjson'), inspected.ndjson, 'utf8');
for (const [i, slide] of presentation.slides.items.entries()) {
  const blob = await presentation.export({ slide, format: 'png', scale: 1 });
  await fs.writeFile(path.join(out, `slide-${String(i + 1).padStart(2, '0')}.png`), new Uint8Array(await blob.arrayBuffer()));
  const layout = await slide.export({ format: 'layout', detail: 'full' });
  await fs.writeFile(path.join(out, `slide-${String(i + 1).padStart(2, '0')}.layout.json`), await layout.text(), 'utf8');
}
const montage = await presentation.export({ format: 'webp', montage: true, scale: 0.5 });
await fs.writeFile(path.join(out, 'montage.webp'), new Uint8Array(await montage.arrayBuffer()));
console.log('inspection', path.join(out, 'inspection.ndjson'));
