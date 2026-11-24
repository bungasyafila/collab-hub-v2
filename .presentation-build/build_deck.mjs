import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const workspaceDir = String.raw`D:\Git\collab-hub-v2`;
const template = String.raw`C:\Users\BUNGA SYAFILA\Downloads\Template Brone.pptx`;
const skillDir = String.raw`C:\Users\BUNGA SYAFILA\.codex\plugins\cache\openai-primary-runtime\presentations\26.1123.11515\skills\presentations`;
const packageRoot = String.raw`C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\node\node_modules\@oai\artifact-tool`;
const runtimeNodeModules = String.raw`C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\node\node_modules`;
const runtimePython = String.raw`C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe`;
const buildDir = path.join(workspaceDir, '.presentation-build');
const outputDir = path.join(workspaceDir, 'deliverables');
const draftPath = path.join(buildDir, 'Progress_Project_COLLAB_HUB_V2_draft_v6.pptx');
const finalPath = path.join(outputDir, 'Progress_Project_COLLAB_HUB_V2.pptx');
const pdfPath = path.join(outputDir, 'Progress_Project_COLLAB_HUB_V2.pdf');
const previewDir = path.join(outputDir, 'preview');
const { FileBlob, PresentationFile } = await import(pathToFileURL(path.join(packageRoot, 'dist', 'artifact_tool.mjs')).href);

const C = {
  navy: '#203864', blue: '#4472C4', blue2: '#2F75B5', pale: '#EEF4FA', pale2: '#DCE8F5',
  ink: '#17263B', muted: '#536477', gray: '#D5DEE8', orange: '#ED7D31', white: '#FFFFFF', green: '#3D7658',
};
const FONT = 'Calibri';
const lineNone = { style: 'solid', fill: 'none', width: 0 };
const lineBlue = { style: 'solid', fill: '#C8D8EA', width: 1.2 };

function addText(slide, name, x, y, w, h, text, size = 19, color = C.ink, bold = false, align = 'left') {
  const shape = slide.shapes.add({ geometry: 'textbox', name, position: { left: x, top: y, width: w, height: h }, fill: 'none', line: lineNone });
  shape.text = text;
  shape.text.style = { fontSize: size, typeface: FONT, color, bold, alignment: align };
  return shape;
}
function addBox(slide, name, x, y, w, h, fill = C.pale, line = lineBlue, geometry = 'roundRect') {
  return slide.shapes.add({ geometry, name, position: { left: x, top: y, width: w, height: h }, fill, line });
}
function addTitle(slide, title) {
  addText(slide, 'slide-title', 52, 42, 1010, 62, title, title.length > 43 ? 34 : 40, C.navy, true);
}
function addFoot(slide, source) {
  addText(slide, 'source-note', 54, 645, 990, 25, source, 12.5, '#667483');
}
function addPill(slide, name, x, y, w, text, fill = C.navy) {
  addBox(slide, `${name}-bg`, x, y, w, 28, fill, { style: 'solid', fill, width: 0.5 }, 'roundRect');
  addText(slide, `${name}-text`, x + 5, y + 3, w - 10, 22, text, 13.5, C.white, true, 'center');
}
function card(slide, name, x, y, w, h, title, body, accent = C.blue) {
  addBox(slide, `${name}-card`, x, y, w, h, C.pale, lineBlue);
  addBox(slide, `${name}-stripe`, x, y, 7, h, accent, { style: 'solid', fill: accent, width: 0 }, 'rect');
  addText(slide, `${name}-title`, x + 20, y + 14, w - 36, 31, title, 21, C.navy, true);
  addText(slide, `${name}-body`, x + 20, y + 51, w - 36, h - 61, body, 16.8, C.ink);
}
function addPageNumber(slide, num) {
  const footer = slide.shapes.items.find(s => s.position && s.position.top > 660 && s.position.width > 150);
  if (footer) footer.text = String(num);
  else addText(slide, 'page-number', 940, 670, 120, 24, String(num), 13, C.navy, true, 'right');
}
function clearBody(slide, pageNo) {
  for (const shape of [...slide.shapes.items]) {
    const p = shape.position;
    if (p && p.top > 660 && p.width > 150) shape.text = String(pageNo);
    else shape.delete();
  }
}
function note(slide, text) { slide.speakerNotes.text = text; }

await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
if (await fs.stat(draftPath).then(() => true).catch(() => false)) throw new Error(`Refusing to overwrite existing draft: ${draftPath}`);

const presentation = await PresentationFile.importPptx(await FileBlob.load(template));
if (presentation.slides.items.length !== 4) throw new Error('Unexpected source template slide count');
const [cover, agenda, bodySource, closing] = presentation.slides.items;
const contentSlides = [bodySource];
for (let i = 0; i < 14; i++) contentSlides.push(presentation.slides.addCopy(bodySource.copy()));
closing.moveTo(17);

// Cover: retain the supplied Brone title layout and inherited marks.
const coverTexts = cover.shapes.items;
coverTexts[0].text = 'COLLAB HUB V2';
coverTexts[1].text = 'Progress Project\nUniversitas Brawijaya';
coverTexts[2].text = 'Snapshot repository: 24 November 2026';
coverTexts[3].text = 'Connect Skills, Opportunities, and Academic Collaboration';
note(cover, 'Pembuka: COLLAB HUB V2 adalah platform web kolaborasi akademik. Tanggal pada cover adalah tanggal snapshot deck, bukan klaim tanggal commit. Sumber: brief proyek dan README.md.');

// Progress overview using the template's supplied outline layout.
const agendaTitle = agenda.shapes.items.find(s => String(s.text).trim() === 'Outline');
const agendaBody = agenda.shapes.items.find(s => String(s.text).includes('1.'));
if (agendaTitle) agendaTitle.text = 'Fondasi sudah terhubung';
if (agendaBody) agendaBody.text = '01. Fitur inti dan alur kolaborasi tersedia\n02. Data demo dan quality pipeline tercatat\n03. Analitik baseline berjalan; evaluasi perlu diperkuat';
const agendaPageMarker = agenda.shapes.items.find(s => s.position && s.position.top > 640 && s.position.width > 200);
if (agendaPageMarker) agendaPageMarker.delete();
note(agenda, 'Ringkasan progres: bedakan modul yang ada di repository dari kualitas bukti analitik. Dataset demo sintetis. Sumber: docs/PROGRESS.md dan snapshot SQLite 24 November 2026.');

const slideContent = [
  {
    title: 'Masalah kolaborasi berawal dari informasi yang tersebar', source: 'Sumber: brief proyek; apps/profiles, apps/opportunities, apps/projects.',
    draw(s) {
      card(s, 'problem-skill', 55, 132, 305, 218, 'Kompetensi sulit dicari', 'Mahasiswa perlu menemukan rekan dengan keterampilan dan minat yang saling melengkapi.');
      card(s, 'problem-opportunity', 385, 132, 305, 218, 'Peluang tersebar', 'Informasi proyek dan aktivitas akademik tidak selalu berada di satu tempat.');
      card(s, 'problem-data', 715, 132, 305, 218, 'Data belum terpakai', 'Profil dan kebutuhan skill dapat diolah untuk membantu pencarian kolaborator.');
      addText(s, 'solution-label', 70, 391, 255, 30, 'SOLUSI V2', 16, C.orange, true);
      addText(s, 'solution-line', 70, 423, 945, 82, 'Satu aplikasi menghubungkan profil, keterampilan, proyek, peluang, komunitas, dan hasil analitik.', 27, C.navy, true);
      addText(s, 'solution-detail', 70, 531, 920, 54, 'Tujuan: membantu pengguna membuat keputusan kolaborasi dengan konteks data yang tersedia.', 18, C.ink);
    },
    notes: 'Hubungkan kebutuhan mahasiswa/dosen dengan fitur yang benar-benar ada di repository. Jangan menyatakan dampak pengguna terukur; platform menyediakan alur dan informasi. Sumber: brief proyek; docs/FEATURE_PARITY.md.'
  },
  {
    title: 'Nilai platform berbeda untuk tiap pengguna', source: 'Sumber: brief proyek; apps/accounts, apps/profiles, apps/analytics.',
    draw(s) {
      card(s, 'benefit-student', 55, 142, 305, 260, 'Mahasiswa', 'Menemukan orang, proyek, dan peluang.\n\nMelihat skill yang cocok atau belum dimiliki.');
      card(s, 'benefit-lecturer', 385, 142, 305, 260, 'Dosen', 'Menampilkan profil akademik dan minat untuk mendukung pencarian rekan kerja.');
      card(s, 'benefit-admin', 715, 142, 305, 260, 'Administrator', 'Mengelola pengguna, impor data, pemeriksaan kualitas, dan dashboard analitik.');
      addBox(s, 'benefit-data-band', 55, 435, 965, 118, '#F7F4EE', { style: 'solid', fill: '#E2D9C8', width: 1 });
      addText(s, 'benefit-data-title', 76, 451, 244, 28, 'Nilai dari pengolahan data', 18, C.navy, true);
      addText(s, 'benefit-data-copy', 76, 486, 885, 50, 'Rangking dan alasan kecocokan membantu pencarian; skill gap memberi indikator pasokan versus kebutuhan, bukan peluang keberhasilan.', 17.5, C.ink);
    },
    notes: 'Manfaat dijelaskan sebagai kapabilitas, bukan hasil dampak yang sudah diukur. Dashboard analitik dan import terbatas pada staff/admin. Sumber: apps/analytics/views.py, apps/data_engineering/views.py, docs/DATA_SCIENCE.md.'
  },
  {
    title: 'Kontribusi tim perlu diisi dari kesepakatan aktual', source: 'Sumber: brief proyek; struktur kode dan docs/DATA_ENGINEERING.md, docs/DATA_SCIENCE.md.',
    draw(s) {
      card(s, 'role-de', 55, 130, 465, 245, 'Data Engineering (DE)', 'Nama: [Nama anggota DE]\n\nFokus bidang: skema data, ORM, ingestion CSV, quality pipeline, dan integrasi backend.', C.blue2);
      card(s, 'role-dsa', 550, 130, 465, 245, 'Data Science & Analytics (DSA)', 'Bunga Syafila Adinda\n\nFokus bidang: persiapan data, ranking rekomendasi, skill gap, team matching, dan analitik.', C.orange);
      addText(s, 'contrib-title', 65, 402, 280, 28, 'Porsi kontribusi tim', 18, C.navy, true);
      addBox(s, 'contrib-placeholder-bar', 65, 441, 950, 68, 'none', { style: 'solid', fill: '#607A9B', width: 1.5 }, 'rect');
      addText(s, 'contrib-placeholder-label', 82, 461, 915, 28, 'DE  [__%]                          DSA  [100% − DE]                          TOTAL  100%', 18, C.navy, true, 'center');
      addText(s, 'contrib-note', 65, 526, 945, 44, 'Nilai belum tersedia; UI/UX, integrasi, dan evaluasi dicatat sebagai kerja bersama.', 17, C.muted);
    },
    notes: 'Jangan isi angka perkiraan. Setelah kesepakatan tim, ganti DE __% dan DSA 100%−DE dengan angka final. Nama DSA berasal dari brief; nama DE tidak tersedia. Persentase bidang bukan hasil git blame.'
  },
  {
    title: 'Data bergerak dari input hingga keputusan pengguna', source: 'Sumber: docs/ARCHITECTURE.md dan docs/DATA_ENGINEERING.md.',
    draw(s) {
      const nodes = [
        ['INPUT DATA', 'profil · skill\nproyek · peluang'], ['DATABASE', 'Django ORM\nSQLite'], ['PREPARATION', 'pilih atribut\nvalidasi & bentuk'],
        ['ANALYTICS', 'ranking · gap\nteam coverage'], ['INFORMATION', 'skor relatif\nalasan & gap'], ['USER DECISION', 'pilih rekan\nproyek · skill'],
      ];
      const x0 = 55, w = 145, gap = 24, y = 185;
      nodes.forEach((n, i) => {
        const x = x0 + i * (w + gap);
        addBox(s, `flow-${i}-box`, x, y, w, 142, i === 3 ? '#E5EFFA' : C.pale, lineBlue);
        addText(s, `flow-${i}-title`, x + 10, y + 18, w - 20, 32, n[0], 15.5, C.blue, true, 'center');
        addText(s, `flow-${i}-body`, x + 9, y + 61, w - 18, 59, n[1], 16, C.ink, false, 'center');
        if (i < nodes.length - 1) addText(s, `flow-${i}-arrow`, x + w + 2, y + 49, gap - 2, 36, '→', 24, C.orange, true, 'center');
      });
      addBox(s, 'de-lane', 65, 388, 440, 100, '#EEF3F8', lineBlue);
      addText(s, 'de-lane-title', 82, 402, 120, 26, 'DE', 18, C.navy, true);
      addText(s, 'de-lane-copy', 190, 401, 298, 64, 'Mengelola ingestion, penyimpanan, validasi, dan integrasi data.', 16, C.ink);
      addBox(s, 'dsa-lane', 525, 388, 490, 100, '#F7F2EB', { style: 'solid', fill: '#E8D9C8', width: 1 });
      addText(s, 'dsa-lane-title', 542, 402, 125, 26, 'DSA', 18, C.navy, true);
      addText(s, 'dsa-lane-copy', 660, 401, 338, 64, 'Mengolah, menganalisis, menilai, dan menjelaskan informasi.', 16, C.ink);
      addText(s, 'flow-foot', 66, 535, 920, 47, 'SQLite menjadi sumber transaksi; service analitik membaca data melalui ORM dan mengembalikan informasi ke halaman aplikasi.', 17, C.muted);
    },
    notes: 'Alur konseptual mengikuti dokumentasi dan arsitektur kode. Analitik tidak memakai warehouse terpisah; agregat dihitung dari transaksi ORM. Sumber: docs/ARCHITECTURE.md, docs/DATA_ENGINEERING.md.'
  },
  {
    title: 'Tahapan analitik punya keluaran yang dapat ditinjau', source: 'Sumber: docs/DATA_SCIENCE.md; data_science/*.py; apps/data_engineering/services.py.',
    draw(s) {
      const stages = [
        ['01  BUSINESS', 'Masalah pencarian\nkolaborator'], ['02  DATA', 'Profil · skill\nproyek · peluang'], ['03  PREPARE', 'ORM · atribut\nvalidasi data'],
        ['04  MODEL', 'Baseline yang\ndapat dijelaskan'], ['05  EVALUATE', 'Feedback relevansi\ndan batas sampel'], ['06  DELIVER', 'Rekomendasi\nDashboard · gap'],
      ];
      const x0 = 54, w = 151, gap = 14, y = 190;
      stages.forEach((st, i) => {
        const x = x0 + i * (w + gap);
        addBox(s, `stage-${i}`, x, y, w, 185, i === 4 ? '#F7F2EB' : C.pale, i === 4 ? { style: 'solid', fill: '#E8D9C8', width: 1 } : lineBlue);
        addText(s, `stage-${i}-title`, x + 9, y + 16, w - 18, 40, st[0], 15.2, C.blue, true, 'center');
        addText(s, `stage-${i}-copy`, x + 9, y + 72, w - 18, 70, st[1], 16, C.ink, false, 'center');
        if (i < stages.length - 1) addText(s, `stage-${i}-arrow`, x + w - 1, y + 77, gap + 2, 30, '›', 27, C.orange, true, 'center');
      });
      addText(s, 'stage-detail', 65, 423, 930, 78, 'Tahap evaluasi memerlukan label relevansi eksplisit. Klik, simpan, atau lamaran tidak diperlakukan sebagai ground truth.', 21, C.navy, true);
      addText(s, 'stage-detail2', 65, 526, 920, 47, 'Jika sampel belum cukup, sistem mengembalikan status tidak memadai; hasil tetap dibatasi konteks data.', 17, C.muted);
    },
    notes: 'Sesuai docs, clustering bersyarat pada kelayakan sampel dan evaluasi rekomendasi memerlukan feedback relevansi minimum. Sumber: docs/DATA_SCIENCE.md, data_science/evaluation.py, data_science/clustering.py.'
  },
  {
    title: 'Database memuat data demo; requirement skill masih tipis', source: 'Snapshot SQLite mode baca-saja · 24 Nov 2026 · 380 baris/run bukan baris unik.',
    draw(s) {
      const stats = [
        ['250', 'akun demo'], ['48', 'skill katalog'], ['1.511', 'relasi user-skill'],
        ['80', 'peluang demo'], ['50', 'proyek demo'], ['4', 'run pipeline sukses'],
      ];
      const positions = [[55,135],[375,135],[695,135],[55,260],[375,260],[695,260]];
      stats.forEach(([v,l],i)=>{
        const [x,y]=positions[i]; addBox(s,`stat-${i}`,x,y,290,104,i===5?'#F7F2EB':C.pale,i===5?{style:'solid',fill:'#E8D9C8',width:1}:lineBlue);
        addText(s,`stat-${i}-value`,x+18,y+12,110,50,v,33,i===5?C.orange:C.navy,true);
        addText(s,`stat-${i}-label`,x+128,y+28,150,38,l,16.5,C.ink,true);
      });
      addText(s, 'sample-title', 55, 399, 325, 28, 'Contoh skill demo anonim', 18, C.navy, true);
      addBox(s, 'sample-table-head', 55, 438, 605, 35, C.navy, {style:'solid',fill:C.navy,width:0}, 'rect');
      addText(s, 'sample-head1', 72, 445, 155, 24, 'Profil', 14, C.white, true);
      addText(s, 'sample-head2', 252, 445, 220, 24, 'Skill', 14, C.white, true);
      addText(s, 'sample-head3', 500, 445, 140, 24, 'Proficiency', 14, C.white, true);
      const rows=[['Demo U-01','Airflow','Advanced'],['Demo U-01','C++','Expert'],['Demo U-02','NLP','Advanced']];
      rows.forEach((r,i)=>{const y=473+i*36;addBox(s,`sample-row-${i}`,55,y,605,36,i%2?C.white:C.pale,{style:'solid',fill:C.gray,width:.6},'rect');addText(s,`sr-${i}-1`,72,y+7,155,23,r[0],14.5,C.ink);addText(s,`sr-${i}-2`,252,y+7,220,23,r[1],14.5,C.ink);addText(s,`sr-${i}-3`,500,y+7,140,23,r[2],14.5,C.ink);});
      addBox(s, 'requirements-callout', 690, 421, 310, 160, '#FFF8F1', {style:'solid',fill:'#E8D9C8',width:1});
      addText(s, 'requirements-num', 712, 443, 268, 48, '1 + 3', 32, C.orange, true);
      addText(s, 'requirements-copy', 712, 493, 260, 63, '1 requirement peluang\n3 requirement proyek', 16.5, C.ink, true);
    },
    notes: 'Snapshot dihitung langsung dari SQLite dengan mode=ro. 250 akun bertanda is_demo; 80 peluang bertajuk [DEMO]; 50 proyek bertajuk [DEMO]. Total requirement: 1 opportunity skill + 3 project skill requirement. Empat run pipeline tersimpan, masing-masing 380 input/380 output/0 rejected; jangan jumlahkan sebagai record unik. Contoh skill dan proficiency dari user demo, identitas disamarkan. Sumber: db.sqlite3, apps/skills/models.py.'
  },
  {
    title: 'Baseline analitik memberi alasan, bukan probabilitas sukses', source: 'Sumber: data_science/recommendation.py, skill_gap.py, team_matching.py, clustering.py.',
    draw(s) {
      card(s,'opportunity-model',55,132,455,157,'Opportunity ranking','65% cakupan required skill\n35% kemiripan konten TF-IDF + cosine',C.blue);
      card(s,'people-model',540,132,455,157,'Collaborator ranking','60% skill komplementer\n40% kemiripan konteks TF-IDF',C.orange);
      card(s,'gap-model',55,315,455,143,'Skill gap','gap = max(0, demand − supply)\nIndikator pasokan, bukan peluang sukses.',C.blue2);
      card(s,'team-model',540,315,455,143,'Team matching','Greedy complementary coverage; menyarankan kandidat dan skill yang belum tercakup.',C.blue2);
      addBox(s,'cluster-model',55,485,940,98,'#F7F2EB',{style:'solid',fill:'#E8D9C8',width:1});
      addText(s,'cluster-model-title',72,498,240,28,'Clustering eksploratif',18,C.navy,true);
      addText(s,'cluster-model-copy',318,498,655,58,'Run tersimpan terbaru: K=3, silhouette 0,0252. Kelompok berpisah lemah; hasil bukan label akademik.',16.5,C.ink);
      addText(s,'cluster-caveat',72,548,900,25,'Feedback relevansi yang tersimpan: 0; metrik evaluasi ranking belum tersedia.',14.5,C.orange,true);
    },
    notes: 'Opportunity ranking 65/35; collaborator ranking 60/40; project matching dan team matching ada pada kode. Silhouette 0.0252 merupakan metrik run terbaru yang tersimpan di SQLite, mengindikasikan pemisahan lemah dan harus dibaca eksploratif. Feedback relevansi nol; jangan menyatakan evaluasi model berhasil. Skor adalah ranking relatif, bukan probabilitas. Sumber: data_science/*.py, db.sqlite3.'
  },
  {
    title: 'Fitur inti mencakup discovery hingga administrasi', source: 'Sumber: apps/*/{models,views,urls,tests}.py dan templates/; status = kode/route tersedia.',
    draw(s) {
      const groups=[
        ['USER & PROFILE','Auth dan role\nProfil, skill, portfolio\nPeople search'],
        ['ACADEMIC COLLAB','Peluang, bookmark, lamaran\nProyek, anggota, task\nPermintaan bergabung'],
        ['DATA-DRIVEN','Rekomendasi orang/peluang/proyek\nSkill gap dan team match\nClustering dashboard staff'],
        ['COMMUNITY & ADMIN','Feed, komentar, reaksi\nMessaging dan notifikasi\nCSV import, quality run, user admin'],
      ];
      groups.forEach((g,i)=>{
        const x=55+i*245; addBox(s,`feature-${i}`,x,151,225,333,i===2?'#E8F0FA':C.pale,i===2?{style:'solid',fill:'#C8D8EA',width:1}:lineBlue);
        addText(s,`feature-${i}-head`,x+14,172,197,44,g[0],15.5,C.blue,true,'center');
        addText(s,`feature-${i}-body`,x+16,239,193,169,g[1],16.2,C.ink,false,'center');
        addPill(s,`feature-${i}-status`,x+50,431,125,'TERSEDIA',C.green);
      });
      addText(s,'feature-note',65,523,915,48,'“Tersedia” berarti terdapat implementasi pada source saat audit; bukan klaim bahwa setiap alur telah diuji manual di browser.',17,C.muted);
    },
    notes: 'Fitur dicocokkan dengan models/views/urls/templates, termasuk project recommendation dalam rekomendasi gabungan. Dashboard staff dan team matching punya pembatas akses. Tidak memasukkan trending skill sebagai fitur khusus karena bukti produk yang cukup spesifik tidak ditemukan. Sumber: apps/*, docs/FEATURE_PARITY.md.'
  },
  {
    title: 'Django menyatukan antarmuka, transaksi, dan analitik', source: 'Sumber: docs/ARCHITECTURE.md, config/urls.py, apps/analytics dan data_science.',
    draw(s) {
      addBox(s,'arch-user',70,151,170,75,'#F7F4EE',{style:'solid',fill:'#E2D9C8',width:1}); addText(s,'arch-user-t',87,174,138,30,'PENGGUNA',18,C.navy,true,'center');
      addText(s,'arch-a1',245,169,45,36,'→',25,C.orange,true,'center');
      addBox(s,'arch-front',300,151,245,75,C.pale,lineBlue); addText(s,'arch-front-t',316,164,214,45,'Browser\nDjango Templates · HTML/CSS/JS',16,C.navy,true,'center');
      addText(s,'arch-a2',552,169,45,36,'→',25,C.orange,true,'center');
      addBox(s,'arch-back',605,137,365,105,'#E8F0FA',lineBlue); addText(s,'arch-back-t',625,151,325,72,'DJANGO MONOLITH\nURL · View/Form · Auth · ORM',18,C.navy,true,'center');
      addText(s,'arch-down',758,248,55,32,'↓',25,C.orange,true,'center');
      addBox(s,'arch-db',640,295,280,84,C.pale,lineBlue); addText(s,'arch-db-t',660,316,240,43,'SQLite · data transaksi',18,C.navy,true,'center');
      addBox(s,'arch-service',300,295,295,132,'#F7F2EB',{style:'solid',fill:'#E8D9C8',width:1});
      addText(s,'arch-service-t',320,313,255,27,'SERVICE ANALITIK',17,C.navy,true,'center');
      addText(s,'arch-service-b',318,351,260,58,'Pandas · NumPy · SciPy\nscikit-learn · Plotly',16,C.ink,false,'center');
      addText(s,'arch-to-service',593,319,48,35,'←',23,C.orange,true,'center');
      addText(s,'arch-to-ui',301,438,634,36,'Hasil: ranking, alasan cocok, skill gap, visual dashboard',18,C.blue,true,'center');
      addText(s,'user-flow',75,511,900,54,'Alur pengguna: lengkapi profil → cari peluang/rekan → tinjau alasan matching → ajukan atau hubungi.',18,C.ink,true,'center');
    },
    notes: 'Diagram mengikuti monolith Django dan ORM; analitik membaca record transaksi SQLite. Rekomendasi proyek ada pada gabungan halaman rekomendasi, bukan dashboard terpisah. Sumber: docs/ARCHITECTURE.md, docs/DATA_SCIENCE.md, apps/recommendations/views.py.'
  },
  {
    title: 'Stack teknologi sesuai dependency proyek', source: 'Sumber: requirements.txt, README.md, config/settings.py.',
    draw(s) {
      const rows=[
        ['BACKEND','Python 3.12  ·  Django 5.2.8  ·  python-dotenv'],
        ['DATABASE','SQLite  ·  Django ORM  ·  migrations'],
        ['FRONTEND','Django Templates  ·  HTML  ·  CSS  ·  JavaScript native'],
        ['DATA PROCESSING','NumPy 2.5.4  ·  Pandas 3.1.1  ·  SciPy 1.18.1'],
        ['ANALYTICS','scikit-learn 1.9.1  ·  Plotly 7.1.0'],
        ['ASSET HANDLING','Pillow 13.0.0  ·  static assets'],
      ];
      rows.forEach((r,i)=>{const y=140+i*72;addBox(s,`tech-row-${i}`,55,y,940,60,i%2?C.white:C.pale,{style:'solid',fill:C.gray,width:.7},'rect');addBox(s,`tech-badge-${i}`,55,y,215,60,i===4?C.blue2:C.navy,{style:'solid',fill:i===4?C.blue2:C.navy,width:0},'rect');addText(s,`tech-badge-text-${i}`,67,y+17,190,28,r[0],15,C.white,true);addText(s,`tech-stack-${i}`,292,y+15,680,34,r[1],18,C.ink,i===0);});
      addText(s,'tech-note',65,584,920,36,'Versi mengikuti requirements.txt; Python 3.12 dicantumkan pada README sebagai runtime lokal.',15.5,C.muted);
    },
    notes: 'Django, numerical stack, Plotly, Pillow dan python-dotenv tercantum di requirements. Versi Python berasal dari README, tidak di-pin oleh requirements. Tidak menambahkan logo yang tidak tersedia di template/workspace. Sumber: requirements.txt, README.md.'
  },
  {
    title: 'Riwayat Git mencatat empat checkpoint utama', source: 'Sumber: git log lokal · working tree saat snapshot memiliki perubahan belum di-commit.',
    draw(s) {
      addBox(s,'timeline-line',95,327,855,5,C.pale2,{style:'solid',fill:C.pale2,width:0},'rect');
      const milestones=[
        ['14 NOV 2026','Fondasi awal','8482214','Initial Django build'],
        ['15 NOV 2026','Redesign V2','916b44e','Penyegaran UI'],
        ['19 NOV 2026','Checkpoint','7679dec','Sebelum integrasi data demo'],
        ['22 NOV 2026','Dataset demo & UI','4762291','Database demo dan motion UI'],
      ];
      milestones.forEach((m,i)=>{
        const x=62+i*245; addBox(s,`timeline-dot-${i}`,x+79,310,35,35,i===3?C.orange:C.blue,{style:'solid',fill:i===3?C.orange:C.blue,width:0},'ellipse');
        addText(s,`timeline-date-${i}`,x,207,198,28,m[0],16,C.orange,true,'center');
        addText(s,`timeline-title-${i}`,x,254,198,42,m[1],18,C.navy,true,'center');
        addText(s,`timeline-hash-${i}`,x,362,198,24,m[2],14.5,C.blue,true,'center');
        addText(s,`timeline-desc-${i}`,x,397,198,63,m[3],15.5,C.ink,false,'center');
      });
      addBox(s,'timeline-now',65,497,920,76,'#F7F2EB',{style:'solid',fill:'#E8D9C8',width:1});
      addText(s,'timeline-now-copy',84,515,880,40,'Snapshot deck: 24 Nov 2026. Perubahan setelah commit 22 Nov tampak di working tree dan belum diberi tanggal commit.',17,C.ink,true,'center');
    },
    notes: 'Tanggal dan commit hash diambil dari `git log --date=short --pretty=format:%h %ad %s -20`. Working tree memiliki banyak file modified/untracked, jadi deck tidak menempatkan perubahan tersebut pada tanggal tertentu. Sumber: git log dan git status.'
  },
  {
    title: 'Bidang kerja DE dan DSA saling melengkapi', source: 'Sumber: dokumentasi dan implementasi; repository tidak mencatat ownership per orang.',
    draw(s) {
      card(s,'job-de',55,132,460,292,'Data Engineering','Data model dan relasi\nDjango backend, ORM, CRUD\nCSV preview/confirm dan quality pipeline\nIntegrasi backend–template\n\nNama anggota: [isi manual]',C.blue);
      card(s,'job-dsa',545,132,460,292,'Data Science & Analytics','Feature preparation\nOpportunity/collaborator ranking\nSkill gap dan team matching\nClustering bersyarat + visualisasi\n\nBunga Syafila Adinda',C.orange);
      addBox(s,'job-joint',55,461,950,108,'#F7F4EE',{style:'solid',fill:'#E2D9C8',width:1});
      addText(s,'job-joint-title',75,477,210,28,'Kerja bersama',18,C.navy,true);
      addText(s,'job-joint-copy',280,477,700,60,'Rencana fitur · navigasi/UI/UX · integrasi sistem · pengujian · evaluasi dan perbaikan.',17,C.ink);
    },
    notes: 'Kartu menunjukkan ruang lingkup bidang dari arsitektur/kode dan brief, bukan bukti pembagian kontribusi individu. Jangan mengklaim seluruh pekerjaan sudah dilakukan oleh satu anggota tanpa konfirmasi kelompok. Sumber: brief, docs/DATA_ENGINEERING.md, docs/DATA_SCIENCE.md.'
  },
  {
    title: 'Screenshot aplikasi perlu ditambahkan dari build terbaru', source: 'Tidak ditemukan screenshot aplikasi di repository/workspace pada saat audit.',
    draw(s) {
      const frames=[['SCREENSHOT ASLI DIPERLUKAN','Dashboard analitik','/analytics/'],['SCREENSHOT ASLI DIPERLUKAN','Rekomendasi','/recommendations/'],['SCREENSHOT ASLI DIPERLUKAN','Team matching','/analytics/team-matching/<slug>/']];
      frames.forEach((f,i)=>{
        const x=55+i*315; addBox(s,`screen-frame-${i}`,x,142,290,297,C.white,{style:'solid',fill:'#8094AB',width:1.5},'rect');
        addText(s,`screen-placeholder-${i}`,x+20,225,250,78,f[0],17,C.muted,true,'center');
        addText(s,`screen-page-${i}`,x+16,344,258,32,f[1],18,C.navy,true,'center');
        addText(s,`screen-route-${i}`,x+16,382,258,30,f[2],13.5,C.blue,false,'center');
      });
      addText(s,'screen-guidance',65,485,925,68,'Ganti setiap bidang dengan tangkapan layar nyata dari aplikasi. Jangan memakai mockup sebagai bukti fitur.',20,C.navy,true,'center');
    },
    notes: 'Pemindaian berkas gambar hanya menemukan aset milik paket Python di .venv, bukan dokumentasi antarmuka aplikasi. Placeholder route diturunkan dari apps/analytics/urls.py dan apps/recommendations/urls.py. Ganti dengan screenshot asli.'
  },
  {
    title: 'Kesiapan evaluasi dibatasi cakupan kebutuhan dan label', source: 'Sumber: snapshot db.sqlite3; docs/PROGRESS.md; docs/TESTING.md.',
    draw(s) {
      card(s,'limit-demand',55,143,290,205,'Requirement skill','Database: 1 requirement peluang + 3 requirement proyek. Cakupan ini membatasi interpretasi skill gap dan team coverage.',C.orange);
      card(s,'limit-feedback',385,143,290,205,'Feedback relevansi','0 baris feedback tersimpan. Precision@K, Recall@K, dan NDCG@K belum dapat dibaca sebagai hasil evaluasi aktual.',C.orange);
      card(s,'limit-cluster',715,143,290,205,'Clustering','Run terbaru: 3 cluster, silhouette 0,0252. Pemisahan rendah; tampilkan sebagai eksplorasi.',C.orange);
      addBox(s,'limit-review',55,392,950,128,'#F3F6F9',lineBlue);
      addText(s,'limit-review-title',77,410,230,28,'Pemeriksaan produk',18,C.navy,true);
      addText(s,'limit-review-copy',292,409,680,83,'Dokumentasi menyatakan review browser, aksesibilitas manual, dan clean install belum tercatat selesai. Working tree juga memiliki perubahan belum di-commit.',17,C.ink);
      addText(s,'limit-meaning',65,552,925,37,'Metrik dan skor membantu triase; keduanya tidak menyatakan probabilitas keberhasilan kolaborasi.',16.5,C.muted,true);
    },
    notes: 'Angka database diverifikasi dengan query baca-saja; docs menyatakan review browser, aksesibilitas, dan clean install belum dilakukan. KMeans terbaru di database mendapat silhouette 0.0252. Feedback relevansi count 0. Sumber: db.sqlite3, docs/PROGRESS.md, docs/TESTING.md.'
  },
  {
    title: 'Prioritas berikutnya memperkuat data dan verifikasi', source: 'Sumber: batasan terdokumentasi dalam docs/PROGRESS.md dan docs/TESTING.md.',
    draw(s) {
      const todo=[
        ['01','Lengkapi kebutuhan skill','Tambah requirement terstruktur pada peluang dan proyek yang digunakan.'],
        ['02','Kumpulkan feedback relevansi','Gunakan penilaian eksplisit untuk evaluasi offline; pisahkan dari klik/lamaran.'],
        ['03','Uji pengalaman di browser','Periksa alur, responsive layout, aksesibilitas dasar, dan screenshot aktual.'],
        ['04','Periksa clean install','Validasi setup Windows dan dokumentasikan hasil run terbaru.'],
      ];
      todo.forEach((t,i)=>{
        const y=136+i*108; addBox(s,`next-${i}`,68,y,920,86,i%2?C.white:C.pale,{style:'solid',fill:C.gray,width:.8},'rect');
        addText(s,`next-${i}-num`,86,y+20,60,40,t[0],22,C.orange,true,'center');
        addText(s,`next-${i}-title`,165,y+14,270,27,t[1],18,C.navy,true);
        addText(s,`next-${i}-copy`,440,y+14,525,56,t[2],16,C.ink);
      });
      addText(s,'next-no-dates',75,585,900,28,'Urutan prioritas; tanggal pengerjaan belum dicantumkan karena tidak tersedia di sumber.',14.5,C.muted);
    },
    notes: 'Rencana diturunkan dari keterbatasan yang sudah dicatat. Tanpa tanggal/target yang tersedia, slide ini tidak membuat jadwal baru. Sumber: docs/PROGRESS.md dan docs/TESTING.md.'
  },
];

for (let i = 0; i < slideContent.length; i++) {
  const slide = contentSlides[i];
  clearBody(slide, i + 3);
  addTitle(slide, slideContent[i].title);
  slideContent[i].draw(slide);
  addFoot(slide, slideContent[i].source);
  note(slide, slideContent[i].notes);
}

// Closing slide preserves the original Brone end layout and has an explicit photo placeholder.
const endShapes = closing.shapes.items;
const endText = endShapes.find(s => String(s.text).includes('Thank You'));
if (endText) endText.text = 'Terima Kasih\nCOLLAB HUB V2';
addBox(closing,'group-photo-frame',285,437,440,170,C.white,{style:'solid',fill:'#607A9B',width:2},'rect');
addText(closing,'group-photo-instruction',305,489,400,62,'MASUKKAN FOTO\nKELOMPOK ASLI',19,C.muted,true,'center');
addText(closing,'team-details',755,449,245,142,'COLLAB HUB V2\n\nDE: [Nama anggota DE]\nDSA: Bunga Syafila Adinda',16,C.navy,true);
addPageNumber(closing,18);
note(closing,'Penutup. Masukkan foto kelompok asli dan nama anggota DE yang benar sebelum presentasi. Sumber nama DSA: brief proyek.');

if (presentation.slides.items.length !== 18) throw new Error(`Expected 18 slides, got ${presentation.slides.items.length}`);
const slideTitles = await presentation.inspect({select:'$.slides[*]',include:['index','title','layout']});
await fs.writeFile(path.join(buildDir,'draft-inspection.ndjson'),slideTitles.ndjson,'utf8');
const draft = await PresentationFile.exportPptx(presentation);
await draft.save(draftPath);
console.log(JSON.stringify({draftPath,slides:presentation.slides.items.length},null,2));
