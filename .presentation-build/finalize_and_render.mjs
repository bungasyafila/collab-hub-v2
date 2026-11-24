import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { spawnSync } from 'node:child_process';

const workspaceDir = String.raw`D:\Git\collab-hub-v2`;
const template = String.raw`C:\Users\BUNGA SYAFILA\Downloads\Template Brone.pptx`;
const skillDir = String.raw`C:\Users\BUNGA SYAFILA\.codex\plugins\cache\openai-primary-runtime\presentations\26.1123.11515\skills\presentations`;
const packageRoot = String.raw`C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\node\node_modules\@oai\artifact-tool`;
const runtimeNodeModules = String.raw`C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\node\node_modules`;
const runtimePython = String.raw`C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe`;
const buildDir = path.join(workspaceDir,'.presentation-build');
const outputDir = path.join(workspaceDir,'deliverables');
const candidatePath = path.join(buildDir,'Progress_Project_COLLAB_HUB_V2_draft_v6.pptx');
const finalPath = path.join(outputDir,'Progress_Project_COLLAB_HUB_V2_reviewed.pptx');
const previewDir = path.join(outputDir,'preview');
const { FileBlob, PresentationFile } = await import(pathToFileURL(path.join(packageRoot,'dist','artifact_tool.mjs')).href);
const { finalizePresentation } = await import(pathToFileURL(path.join(skillDir,'container_tools','artifact_tool_utils.mjs')).href);
const hash = spawnSync(runtimePython,['-c','import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())',template],{encoding:'utf8'});
if(hash.status!==0) throw new Error(`Could not hash template: ${hash.stderr}`);
process.env.RUNTIME_NODE_MODULES = runtimeNodeModules;

const finalizer = await finalizePresentation({
  workspaceDir, candidatePath, finalPath, pythonExecutable:runtimePython,
  explicitTotalSlideCount:18,
  integrityValidatorPath:path.join(skillDir,'container_tools','inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skillDir,'container_tools','inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit'],
  fontPolicy:{basis:'reference',families:['Arial','Calibri','Courgette','Montserrat'],referencePath:template,referenceSha256:hash.stdout.trim()},
  verifyArtifactToolImport:true,
  receiptPath:path.join(buildDir,'Progress_Project_COLLAB_HUB_V2_v2.validation.json'),
});
await fs.writeFile(path.join(buildDir,'finalizer-result-v2.json'),JSON.stringify(finalizer,null,2),'utf8');

const presentation = await PresentationFile.importPptx(await FileBlob.load(finalPath));
if(presentation.slides.items.length!==18) throw new Error(`Final slide count is ${presentation.slides.items.length}, expected 18`);
await fs.mkdir(previewDir,{recursive:true});
const layoutDir=path.join(buildDir,'final-layouts');
await fs.mkdir(layoutDir,{recursive:true});
for(const [i,slide] of presentation.slides.items.entries()){
  const stem=`slide-${String(i+1).padStart(2,'0')}`;
  const png=await presentation.export({slide,format:'png',scale:1});
  await fs.writeFile(path.join(previewDir,`${stem}.png`),new Uint8Array(await png.arrayBuffer()));
  const layout=await slide.export({format:'layout',detail:'full'});
  await fs.writeFile(path.join(layoutDir,`${stem}.layout.json`),await layout.text(),'utf8');
}
const montage=await presentation.export({format:'webp',montage:true,scale:0.5});
await fs.writeFile(path.join(previewDir,'montage.webp'),new Uint8Array(await montage.arrayBuffer()));
const inspected=await presentation.inspect({select:'$.slides[*]',include:['index','layout','title','elements.name','elements.kind','elements.text','notes.text']});
await fs.writeFile(path.join(buildDir,'final-inspection.ndjson'),inspected.ndjson,'utf8');
console.log(JSON.stringify({finalPath,previewDir,slides:presentation.slides.items.length,finalizer},null,2));
