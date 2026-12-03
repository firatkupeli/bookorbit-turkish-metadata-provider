import assert from 'node:assert/strict';
import {readFile, writeFile} from 'node:fs/promises';
import vm from 'node:vm';
import {createBookZip} from '../app/static/zip.js';

// Exercise the real state-transfer functions with simple input elements.
class Element {
  constructor(tag = 'div') {
    this.tagName = tag.toUpperCase();
    this.value = '';
    this.checked = false;
    this.hidden = false;
    this.disabled = false;
    this.children = [];
    this.attributes = new Map();
    this.dataset = {};
    this.classList = {toggle() {}, add() {}, remove() {}};
  }
  append(...children) {this.children.push(...children);}
  prepend(...children) {this.children.unshift(...children);}
  replaceChildren(...children) {this.children = [...children];}
  setAttribute(key, value) {this.attributes.set(key, value);}
  getAttribute(key) {return this.attributes.get(key);}
  removeAttribute(key) {this.attributes.delete(key);}
  addEventListener(name, handler) {this.handlers ??= {}; this.handlers[name] = handler;}
  focus() {}
  remove() {}
}
const elements = new Map();
const document = {
  getElementById(id) {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  },
  createElement: tag => new Element(tag),
  createTextNode: text => ({textContent: text}),
  querySelector: () => new Element(),
  querySelectorAll: () => [],
  body: new Element(),
};
const context = vm.createContext({
  document, console, URL, File, Blob, FormData, Response, Headers, URLSearchParams,
  structuredClone, crypto, clearTimeout, setTimeout: fn => {fn(); return 0;},
});
for (const name of ['dates.js', 'queue.js', 'work.js', 'repair.js']) {
  vm.runInContext(await readFile(new URL('../app/static/' + name, import.meta.url), 'utf8'), context);
}
const app = await readFile(new URL('../app/static/app.js', import.meta.url), 'utf8');
vm.runInContext(app.slice(0, app.indexOf("$('send-reader').addEventListener")), context);
const run = code => vm.runInContext(code, context);

run(`
function entry(id) {
  return {id, file: new File(['original-' + id], id + '.epub'), current: {
    metadata: {title: id, authors: ['Yazar'], published_date: '2025-02-27T12:30:00+03:00'},
    epub_version: '2.0', input_format: 'epub', can_replace_cover: true
  }, editor: null, checked: true, stage: 'review', message: 'Kontrol et'};
}
const first=entry('bir'), second=entry('iki');
books.push(first,second);
activateBook(first);
$('title').value='Birinci kitaba özel';
choices.title.use=true;choices.title.manual=true;
$('output-format').value='kepub';
manualCover=new File(['image'],'manual.png');manualUrl='blob:first-cover';
coverCandidate='manual';coverUsed=true;
codeJob={id:'first-code',expires:Date.now()+10000};
saveActiveBook();
activateBook(first);
if(codeJob?.id!=='first-code')throw new Error('Reselecting the same book must retain its code');
const firstFingerprint=fingerprint();
activateBook(second);
`);
assert.equal(run('metadata().title'), 'iki');
assert.equal(run('coverUsed'), false);
assert.equal(run('codeJob'), null);
assert.equal(run("$('output-format').value"), 'original');
assert.notEqual(run('fingerprint()'), run('firstFingerprint'));
run('activateBook(first)');
assert.equal(run('metadata().title'), 'Birinci kitaba özel');
assert.equal(run('metadata().published_date'), '2025-02-27T12:30:00+03:00');
assert.equal(run('coverUsed'), true);
assert.equal(run("$('output-format').value"), 'kepub');
run("selectEditorView('send');codeJob={id:'retained',expires:Date.now()+10000};selectEditorView('books');selectEditorView('edit');");
assert.equal(run("$('books-pane').hidden"), true);
assert.equal(run("$('edit-pane').hidden"), false);
assert.equal(run("$('send-pane').hidden"), true);
assert.equal(run('codeJob.id'), 'retained');
assert.equal(run('metadata().title'), 'Birinci kitaba özel');
assert.equal(run("$('book-title').textContent"), 'Birinci kitaba özel');
assert.equal(run("$('book-thumb').src"), 'blob:first-cover');
run('navigateBook(1)');
assert.equal(run('activeEntry.id'), 'iki');
assert.equal(run('codeJob'), null);
assert.equal(run("$('book-title').textContent"), 'iki');
run('navigateBook(-1)');
assert.equal(run('metadata().title'), 'Birinci kitaba özel');
run("selectEditorView('books')");
assert.equal(run("$('action-bar').hidden"), true);
run("selectEditorView('edit')");
assert.equal(run("$('action-bar').hidden"), false);
console.log('Three panels, selected-book context and next/previous navigation passed.');

run(`
coverUsed=false;coverId='kitapsec:9786255539007';
selected={providerId:coverId};choices.publisher.offered=true;
applyBulk(false);
`);
assert.equal(run('coverUsed'), false, 'Use all metadata must preserve the cover choice');
console.log('Per-book edits, dates, format, cover and code isolation passed.');

run(`
function report() {return {errors:0,warnings:0,stats:{files:2,reading_order:1,images:1,checked_documents:1},issues:[],scope:'test'};}
activeEntry=null;file=null;current=null;prepared=null;
books.splice(0);
books.push(entry('exact'),entry('review'),entry('missing'));
for(const id of fields)$('batch-field-'+id).checked=true;
$('batch-cover').checked=false;
$('batch-source').value='auto';
requestSearch=async()=>{
  const book={providerId:'kitapsec:9786255539007',title:'Kaynak kitabı',authors:['Yazar'],publisher:'Yayınevi',isbn13:'9786255539007',url:'https://www.kitapsec.com/Products/demo.html',cover:'https://cdn.kitapsec.com/demo.png'};
  return {matches:activeEntry.id==='missing'?[]:[book],exact:activeEntry.id==='exact'?[book.providerId]:[],trail:'Kitapseç'};
};
const exports=[];
api=async(path,options)=>{
  if(path==='/web/epub/export'){
    exports.push(JSON.parse(options.body.get('options')));
    return new Response(new Blob(['edited']),{headers:{'Content-Disposition':"attachment; filename*=UTF-8''exact-kunye.epub"}});
  }
  if(path==='/web/epub/check')return new Response(JSON.stringify({report:report()}));
  throw new Error('Unexpected request '+path);
};
activateBook(books[0]);
`);
await run('findBatchMetadata()');
assert.equal(run('books[0].stage'), 'ready', run('books[0].message'));
assert.equal(run('books[1].stage'), 'review');
assert.match(run('books[1].message'), /Baskını seç/);
assert.match(run('books[2].message'), /Elle düzenle/);
assert.equal(run('exports.length'), 1);
assert.equal(run('exports[0].cover_provider_id'), null);
assert.equal(run('books[0].editor.coverUsed'), false);
assert.equal(run('activeEntry.id'), 'exact');
run("$('title').value='Sonradan değişti';choices.title.manual=true;choices.title.use=true;invalidate();");
assert.equal(run('books[0].stage'), 'review');
assert.equal(run('books[0].editor.prepared'), null);
console.log('Automatic exact-ISBN preparation, review queue and invalidation passed.');

run(`
api=async(path,options)=>{
  if(path!=='/web/epub/read')throw new Error('Unexpected upload route');
  if(options.body.get('file').name==='bozuk.epub')throw new Error('Geçersiz EPUB');
  return new Response(JSON.stringify(entry('loaded').current));
};
`);
await run("addBooks([new File(['broken'],'bozuk.epub'),new File(['valid'],'saglam.epub')])");
assert.equal(run('books.at(-2).stage'), 'error');
assert.equal(run('books.at(-2).checked'), false);
assert.equal(run('activeEntry.file.name'), 'saglam.epub');
assert.ok(run('books.at(-1).current'));
console.log('A failed upload does not prevent loading the next book.');

run('startQueueWork(1);let attempts=0;');
const retried = await run(`queueRequest(async()=>{
  attempts++;
  if(attempts===1)throw Object.assign(new Error('wait'),{code:'provider_rate_limited',retryAfter:1});
  return 'ok';
})`);
assert.equal(retried, 'ok');
assert.equal(run('attempts'), 2);
run('batchStopped=true');
await assert.rejects(run("queueRequest(async()=>{throw new Error('must not run')})"), {code:'batch_stopped'});
console.log('Rate-limit retry and cancellation passed.');

// Only visible selections are processed; Turkish title, author and file searches combine with status.
run(`
batchStopped=false;finishQueueWork();activeEntry=null;books.splice(0);
const filled=entry('filled'), hidden=entry('hidden');
filled.current.metadata={title:'İÇTEN İNANANLAR',authors:['İpek Şahin'],publisher:'',description:'',series_name:'Eski Seri',series_index:'',language:'tr'};
hidden.stage='ready';hidden.file=new File(['hidden'],'Gizli-Dosya.epub');
books.push(filled,hidden);activateBook(filled);installQueue();
$('queue-search').value=' ipek ';$('queue-filter').value='review';renderQueue();
`);
assert.equal(run('visibleBooks().length'), 1);
assert.equal(run('visibleBooks()[0].id'), 'filled');
run("$('queue-search').value='içten';renderQueue();");
assert.equal(run('visibleBooks()[0].id'), 'filled');
run("$('queue-search').value='GİZLİ-DOSYA';$('queue-filter').value='ready';renderQueue();");
assert.equal(run('visibleBooks()[0].id'), 'hidden');
run("$('queue-filter').value='error';renderQueue();");
assert.equal(run('visibleBooks().length'), 0);
assert.equal(run("$('queue-empty').hidden"), false);
run(`
$('queue-search').value='ipek';$('queue-filter').value='all';renderQueue();
$('queue-select-all').handlers.change({target:{checked:false}});
`);
assert.equal(run('filled.checked'), false);
assert.equal(run('hidden.checked'), true);
run(`
$('queue-select-all').handlers.change({target:{checked:true}});
$('description').value='';choices.description.manual=true;choices.description.use=true;
$('batch-empty-only').checked=true;
for(const id of fields)$('batch-field-'+id).checked=true;
const calls=[];
requestSearch=async()=>{
  calls.push(activeEntry.id);
  const book={providerId:'kitapsec:9786255539007',title:'Yeni başlık',authors:['Kaynak yazarı'],
    publisher:'Yeni Yayınevi',description:'Silinen açıklamayı geri koyma',languageCode:'en',
    series:[{series:'Başka Seri',sequence:'7'}],url:'https://www.kitapsec.com/Products/demo.html'};
  return {matches:[book],exact:[book.providerId]};
};
const savedExports=[];
api=async(path,options)=>{
  if(path==='/web/epub/export'){
    savedExports.push(JSON.parse(options.body.get('options')));
    return new Response(new Blob(['edited']));
  }
  if(path==='/web/epub/check')return new Response(JSON.stringify({report:report()}));
  throw new Error('Unexpected request '+path);
};
`);
await run('findBatchMetadata()');
assert.equal(run('calls.join()'), 'filled');
assert.equal(run('savedExports[0].metadata.title'), 'İÇTEN İNANANLAR');
assert.equal(run('savedExports[0].metadata.authors.join()'), 'İpek Şahin');
assert.equal(run('savedExports[0].metadata.publisher'), 'Yeni Yayınevi');
assert.equal(run('savedExports[0].metadata.description'), '', 'Intentional manual clear must survive');
assert.equal(run('savedExports[0].metadata.series_name'), 'Eski Seri');
assert.equal(run('savedExports[0].metadata.series_index'), '', 'A different series cannot supply an index');
assert.equal(run('savedExports[0].metadata.language'), 'tr');
assert.equal(run('savedExports[0].cover_provider_id'), null);
console.log('Combined Turkish filters, visible selection, empty-only metadata and series consistency passed.');

// Resume the same originals and choices without preparing or sending anything.
const {packWork} = await import('../app/static/work-store.js');
run(`
$('queue-search').value='ipek';$('queue-filter').value='all';
$('token').value='private-token';$('mail-key').value='private-key';
$('verification-email').value='private@example.invalid';$('mail-code').value='123456';
const model=workModel();
`);
context.record = structuredClone(packWork(run('model')));
run('hydrateWork(record)');
assert.equal(run('books.length'), 2);
assert.equal(run('activeEntry.id'), 'filled');
assert.equal(run('metadata().publisher'), 'Yeni Yayınevi');
assert.equal(run('metadata().description'), '');
assert.equal(run("$('queue-search').value"), 'ipek');
assert.equal(run("$('token').value"), '');
assert.equal(run("$('mail-key').value"), '');
assert.equal(run("$('verification-email').value"), '');
assert.equal(run("$('mail-code').value"), '');
assert.equal(run('codeJob'), null);
assert.equal(run('prepared'), null);
assert.equal(run('savedExports.length'), 1, 'Restore must not prepare or send a book');
assert.equal(await run('books[0].file.text()'), 'original-filled');
console.log('Work restore retains edits, filters and originals, clears secrets and makes no requests.');

run(`
coverBlob=new Blob(['saved source cover'],{type:'image/jpeg'});
coverUrl=URL.createObjectURL(coverBlob);coverId='kitapsec:9786255539007';
coverHash='a'.repeat(64);coverCandidate='source';coverUsed=true;
const sourceModel=workModel();
`);
context.sourceRecord = structuredClone(packWork(run('sourceModel')));
run('hydrateWork(sourceRecord)');
assert.equal(run('coverUsed'), true);
assert.equal(run('restoredSourceCover'), true);
run(`
const restoredUploads=[];
api=async(path,options)=>{
  if(path==='/web/epub/export'){
    restoredUploads.push({options:JSON.parse(options.body.get('options')),cover:options.body.get('cover')});
    return new Response(new Blob(['output']));
  }
  if(path==='/web/epub/check')return new Response(JSON.stringify({report:report()}));
  throw new Error('Restored covers must not be fetched again: '+path);
};
`);
await run("prepareBook('original')");
assert.equal(await run('restoredUploads[0].cover.text()'), 'saved source cover');
assert.equal(run('restoredUploads[0].options.cover_provider_id'), null);
assert.equal(run('restoredUploads[0].options.expected_cover_sha256'), 'a'.repeat(64));
await run('findBatchMetadata()');
assert.equal(run('coverUsed'), true, 'Metadata-only batches must retain the chosen saved cover');
assert.equal(await run('coverBlob.text()'), 'saved source cover');
console.log('Saved source-cover bytes are exported without re-fetch, and retained by metadata-only batches.');

// New tags behave like the other per-book fields and are preserved by empty-only batches.
run(`
activeEntry=null;file=null;current=null;books.splice(0);
const tagged=entry('tagged'),untagged=entry('untagged'),cleared=entry('cleared');
tagged.current.metadata.tags=['Roman'];untagged.current.metadata.tags=[];cleared.current.metadata.tags=['Silinecek'];
books.push(tagged,untagged,cleared);activateBook(cleared);editTags([]);saveActiveBook();
$('queue-search').value='';$('queue-filter').value='all';$('batch-empty-only').checked=true;
const tagOutputs=[];
requestSearch=async()=>{
  const book={providerId:'kitapsec:9786255539007',title:activeEntry.id,authors:['Yazar'],tags:['Kaynak','Yeni'],url:'https://www.kitapsec.com/Products/demo.html'};
  return {matches:[book],exact:[book.providerId]};
};
api=async(path,options)=>{
  if(path==='/web/epub/export'){tagOutputs.push(JSON.parse(options.body.get('options')));return new Response(new Blob(['output']));}
  if(path==='/web/epub/check')return new Response(JSON.stringify({report:report()}));
  throw new Error('Unexpected '+path);
};
`);
await run('findBatchMetadata()');
assert.equal(run('tagOutputs[0].metadata.tags.join()'),'Roman');
assert.equal(run('tagOutputs[0].preserve_tags'),true);
assert.equal(run('tagOutputs[1].metadata.tags.join()'),'Kaynak,Yeni');
assert.equal(run('tagOutputs[2].metadata.tags.length'),0,'Intentional tag clear survives empty-only updates');
run('activateBook(tagged);editTags([" Roman ","roman","Gizem",""]);');
assert.equal(run('metadata().tags.join()'),'Roman,Gizem');
run('activateBook(untagged);activateBook(tagged);');
assert.equal(run('metadata().tags.join()'),'Roman,Gizem');
assert.equal(run('differenceOnly'),true,'Edition selection defaults to differences');
// Preserve focus when a differing row is edited to match its original value.
run(`
$('title').value=original('title');choices.title.manual=true;
document.activeElement=$('title');$('row-title').contains=element=>element===$('title');renderState();
`);
assert.equal(run("$('row-title').hidden"),false);
run('document.activeElement=null;renderState();');
assert.equal(run("$('row-title').hidden"),true);
assert.equal(run("$('row-isbn').hidden"),true,'Both-empty rows are hidden');
assert.equal(run("$('row-tags').hidden"),false,'Changed tags remain visible');
console.log('Tags, empty-only batches, per-book state and default differences with focus retention passed.');

// Legacy snapshot migration reads only our own uploaded file endpoint, not a source or sender.
context.legacyRecord=structuredClone(packWork(run('workModel()')));
context.legacyRecord.items[0].current.metadata.tags=null;
run(`
const migrationCalls=[];
api=async(path,options)=>{migrationCalls.push(path);return new Response(JSON.stringify({metadata:{tags:['Dosyadaki etiket']}}));};
`);
await run('migrateWorkTags(legacyRecord)');
assert.equal(context.legacyRecord.items[0].current.metadata.tags.join(),'Dosyadaki etiket');
assert.equal(context.legacyRecord.items[0].editor.fields.tags.choice.use,false);
assert.equal(run('migrationCalls.join()'),'/web/epub/read');
console.log('Legacy work recovers original tags without source lookup or delivery.');

run(`
activeEntry=null;file=null;current=null;books.splice(0);
const broken=entry('broken'),healthy=entry('healthy'),last=entry('last');
books.push(broken,healthy,last);activateBook(broken);
$('title').value='Elle yazdığım başlık';choices.title.use=true;choices.title.manual=true;
const repairCalls=[];
api=async(path,options)=>{
  repairCalls.push(path);
  if(path==='/web/epub/repair')return new Response(new Blob(['repaired-broken']),{headers:{'X-Repair-Files':'2','X-Repair-Edits':'5'}});
  if(path==='/web/epub/export')return new Response(options.body.get('file'));
  if(path==='/web/epub/check'){
    const content=await options.body.get('file').text(),data=report();
    if(content==='original-broken'){data.errors=2;data.issues=[{severity:'error',code:'invalid_xml',message:'XML',file:'chapter-09.xhtml'}];}
    return new Response(JSON.stringify({report:data}));
  }
  throw new Error('Unexpected repair request '+path);
};
`);
await run('readyAndNext()');
assert.equal(run('activeEntry.id'),'broken');
assert.equal(run('broken.stage'),'error');
assert.equal(run("$('repair-book').disabled"),false);
run('skipBook()');
assert.equal(run('activeEntry.id'),'healthy');
assert.equal(run('broken.stage'),'error','Skipping must never mark a faulty book ready');
assert.equal(run('broken.skipped'),true);
await run('readyAndNext()');
assert.equal(run('activeEntry.id'),'last');
await run('readyAndNext()');
assert.equal(run('nextPendingBook()'),undefined,'Explicitly skipped books must not keep returning in the queue');
run('activateBook(broken)');
await run('repairBook()');
assert.equal(await run('workingFile().text()'),'repaired-broken');
assert.equal(await run('broken.file.text()'),'original-broken','The uploaded original must be retained');
assert.equal(run('metadata().title'),'Elle yazdığım başlık');
assert.equal(run('broken.skipped'),false);
context.repairedWork=structuredClone(packWork(run('workModel()')));
run('hydrateWork(repairedWork)');
assert.equal(await run('workingFile().text()'),'repaired-broken','Resume must retain the repaired working copy');
await run('readyAndNext()');
assert.equal(run('activeEntry.stage'),'ready');
run('undoRepair()');
assert.equal(await run('workingFile().text()'),'original-broken');
assert.equal(run('metadata().title'),'Elle yazdığım başlık','Undoing repair must preserve metadata edits');
await run('readyAndNext()');
assert.equal(run('activeEntry.stage'),'error');
assert.equal(run('books.filter(book=>book.stage==="ready").length'),2);
console.log('Faulty-book blocking, skip-and-continue, working-copy repair/undo, resume and metadata retention passed.');

const archive = await createBookZip([
  {name:'Şehit-kunye.epub',blob:new Blob(['first EPUB'])},
  {name:'Şehit-kunye.epub',blob:new Blob(['second EPUB'])},
  {name:'Şehit-kunye.kepub.epub',blob:new Blob(['Kobo EPUB'])},
]);
if (process.argv[2]) await writeFile(process.argv[2], new Uint8Array(await archive.arrayBuffer()));
await assert.rejects(createBookZip([]));
await assert.rejects(createBookZip([{name:'big.epub',blob:{size:0x100000000}}]));
console.log('UTF-8 EPUB/KEPUB ZIP and classic ZIP size bounds passed.');
