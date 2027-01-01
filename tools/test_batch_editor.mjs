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
  testCreateBookZip:createBookZip,
  structuredClone, crypto, clearTimeout, setTimeout: fn => {fn(); return 0;},
});
for (const name of ['dates.js', 'queue.js', 'work.js', 'repair.js']) {
  let script=await readFile(new URL('../app/static/' + name, import.meta.url), 'utf8');
  // Only replace the browser module loader; the queue and ZIP code remain real.
  if(name==='queue.js')script=script.replace("await import('/assets/zip.js?v=' + document.body.dataset.assetTag)", '({createBookZip:testCreateBookZip})');
  vm.runInContext(script, context);
}
const app = await readFile(new URL('../app/static/app.js', import.meta.url), 'utf8');
vm.runInContext(app.slice(0, app.indexOf("$('send-reader').addEventListener")), context);
const run = code => vm.runInContext(code, context);
run('const originalRequestSearch=requestSearch;');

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
run("selectEditorView('health')");
assert.equal(run("$('health-pane').hidden"), false);
assert.equal(run("$('edit-pane').hidden"), true);
assert.equal(run("$('output-options').hidden"), true);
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
console.log('Four panels, selected-book context and next/previous navigation passed.');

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
assert.equal(run('activeEntry.id'),'healthy');
run("activateBook(books.find(book=>book.id==='broken'))");
assert.equal(run('activeEntry.stage'),'ready');
run('undoRepair()');
assert.equal(await run('workingFile().text()'),'original-broken');
assert.equal(run('metadata().title'),'Elle yazdığım başlık','Undoing repair must preserve metadata edits');
await run('readyAndNext()');
assert.equal(run('activeEntry.stage'),'error');
assert.equal(run('books.filter(book=>book.stage==="ready").length'),2);
console.log('Faulty-book blocking, skip-and-continue, working-copy repair/undo, resume and metadata retention passed.');

run(`
activeEntry=null;file=current=prepared=null;books.splice(0);
const earlier=entry('önceki'), toApply=entry('düzenlenen'), skippedNext=entry('atlanan');
const unreadableNext=entry('açılamayan'), alreadyReady=entry('hazır sıradaki');
earlier.stage=alreadyReady.stage='ready';
skippedNext.skipped=true;
unreadableNext.current=null;
books.push(earlier,toApply,skippedNext,unreadableNext,alreadyReady);
activateBook(toApply);selectEditorView('edit');
$('title').value='Kaydedilen yeni başlık';choices.title.use=true;choices.title.manual=true;
api=async(path,options)=>{
  if(path==='/web/epub/export')return new Response(options.body.get('file'));
  if(path==='/web/epub/check')return new Response(JSON.stringify({report:report()}));
  throw new Error('Unexpected preparation request '+path);
};
`);
await run('readyAndNext()');
assert.equal(run('activeEntry.id'),'hazır sıradaki','Apply and next must open a book that is already ready');
assert.equal(run('editorView'),'edit');
assert.equal(run('toApply.stage'),'ready');
assert.equal(run('toApply.editor.fields.title.value'),'Kaydedilen yeni başlık');
assert.ok(run('toApply.editor.prepared.blob'));
assert.match(run("$('status').textContent"),/hazır sıradaki.*düzenlemeye açıldı/);
run("earlier.stage='review'");
await run('readyAndNext()');
assert.equal(run('activeEntry.id'),'hazır sıradaki','Finishing the list must not wrap to an earlier book');
assert.equal(run('editorView'),'books');
assert.match(run("$('status').textContent"),/Listenin sonuna geldin/);
console.log('Apply and next preserves the prepared book, opens the next ready book, and returns to the list at the end.');

run(`
activeEntry=null;books.splice(0);file=current=prepared=null;
const brokenLinks=entry('kopuk-baglantilar'), mixedErrors=entry('karma-hatalar'), healthyLinks=entry('saglam');
books.push(brokenLinks,mixedErrors,healthyLinks);activateBook(brokenLinks);
$('queue-search').value='';$('queue-filter').value='all';$('batch-output-format').value='original';
$('publisher').value='Elle düzenlenen yayınevi';
choices.publisher.use=true;choices.publisher.manual=true;
api=async(path,options)=>{
  if(path==='/web/epub/export'){
    const upload=options.body.get('file');
    const metadata=JSON.parse(options.body.get('options')).metadata;
    return new Response(JSON.stringify({input:await upload.text(),metadata}),{
      headers:{'Content-Disposition':"attachment; filename*=UTF-8''"+upload.name.replace('.epub','-kunye.epub')}
    });
  }
  if(path==='/web/epub/check'){
    const {input}=JSON.parse(await options.body.get('file').text());
    const result=report();
    if(input!=='original-saglam'){
      result.issues=Array.from({length:4},(_,index)=>({
        severity:'error',code:'broken_anchor',message:'Eksik hedef #'+(index+1)
      }));
      if(input==='original-karma-hatalar'){
        result.issues.push({severity:'error',code:'missing_resource',message:'Eksik bölüm'});
      }
      result.errors=result.issues.length;
    }
    return new Response(JSON.stringify({report:result}));
  }
  throw new Error('Unexpected book request '+path);
};
requestSearch=async()=>{
  const match={providerId:'kitapyurdu:1',title:original('title'),publisher:'Kaynak yayınevi',
    url:'https://www.kitapyurdu.com/kitap/ornek/1.html'};
  return {matches:[match],exact:[match.providerId]};
};
let brokenLinkZip;
downloadBlob=blob=>{brokenLinkZip=blob;};
`);
await run('readyAndNext()');
assert.equal(run('activeEntry.id'),'karma-hatalar');
assert.equal(run('brokenLinks.stage'),'ready');
assert.match(run('brokenLinks.message'),/4 kopuk bölüm bağlantısı/);
assert.equal(run('brokenLinks.editor.prepared.data.report.errors'),4);
assert.match(run("$('status').textContent"),/kopuk bölüm bağlantısı/);
run('activateBook(brokenLinks)');
assert.equal(run("$('repair-book').disabled"),false);
run('activateBook(mixedErrors)');
await run('readyAndNext()');
assert.equal(run('activeEntry.id'),'karma-hatalar');
assert.equal(run('mixedErrors.stage'),'error');
assert.equal(run('blocksBatchExport({...brokenLinks.editor.prepared.data.report, errors:5, issues_truncated:true})'),true);
await run('findBatchMetadata()');
assert.equal(run('brokenLinks.stage'),'ready');
assert.equal(run('healthyLinks.stage'),'ready');
assert.equal(run('mixedErrors.stage'),'error');
assert.match(run("$('batch-download').textContent"),/ZIP indir \(2\)/);
await run('downloadQueue()');
const exportedLinksZip = await run('brokenLinkZip.text()');
assert.match(exportedLinksZip,/kopuk-baglantilar-kunye\.epub/);
assert.match(exportedLinksZip,/Elle düzenlenen yayınevi/);
assert.match(exportedLinksZip,/saglam-kunye\.epub/);
assert.doesNotMatch(exportedLinksZip,/karma-hatalar-kunye\.epub/);
assert.match(run("$('status').textContent"),/1 kitap kopuk bölüm bağlantılarıyla eklendi/);
console.log('Books with missing internal targets advance and download in bulk, with their findings and edits retained.');

// The shared output override must not alter per-book preferences or include
// hidden, unselected, review or faulty entries. Use the actual queue and ZIP writer.
run(`
activeEntry=null;books.splice(0);file=current=prepared=null;
const groupA=entry('Toplu A'),groupB=entry('Toplu B'),groupHidden=entry('Gizli'),groupReview=entry('Toplu kontrol');
for(const item of [groupA,groupB,groupHidden])item.stage='ready';
groupB.current.input_format='kepub';
books.push(groupA,groupB,groupHidden,groupReview);activateBook(groupA);
$('title').value='Toplu A elle başlık';choices.title.use=true;choices.title.manual=true;
$('output-format').value='original';saveActiveBook();activateBook(groupB);
$('output-format').value='kepub';saveActiveBook();activateBook(groupA);
$('queue-search').value='toplu';$('queue-filter').value='all';
$('batch-output-format').value='kepub';
const queueExports=[],queueDownloads=[];
let groupFailure=false,groupCancel=false;
prepareBook=async format=>{
  queueExports.push({id:activeEntry.id,format,title:metadata().title,cover:coverUsed});
  const data=report();if(groupFailure&&activeEntry.id===groupA.id)data.errors=1;
  if(groupCancel)batchStopped=true;
  const name=activeEntry.id+'-kunye'+(format==='kepub'||current.input_format==='kepub'?'.kepub.epub':'.epub');
  return {name,blob:new Blob([JSON.stringify(queueExports.at(-1))]),data:{report:data}};
};
downloadBlob=(blob,name)=>queueDownloads.push({blob,name});
renderQueue();
`);
assert.match(run("$('batch-download').textContent"), /KEPUB ZIP indir \(2\)/);
await run('downloadQueue()');
assert.equal(run('queueExports.length'),2);
assert.equal(run('queueExports.every(item=>item.format==="kepub")'),true);
assert.equal(run('queueExports[0].title'),'Toplu A elle başlık');
assert.equal(run('queueExports.every(item=>!item.cover)'),true);
assert.equal(run('groupA.editor.outputFormat'),'original');
assert.equal(run('groupB.editor.outputFormat'),'kepub');
assert.equal(run('activeEntry.id'),'Toplu A');
assert.equal(run("$('output-format').value"),'original');
assert.equal(run('queueDownloads.length'),1,run("$('status').textContent"));
if(process.argv[2])await writeFile(process.argv[2]+'.kepub.zip',new Uint8Array(await run('queueDownloads[0].blob.arrayBuffer()')));
run("$('batch-output-format').value='per-book';queueExports.splice(0);");
await run('downloadQueue()');
assert.equal(run('queueExports.map(item=>item.format).join()'),'original,kepub');
run("$('batch-output-format').value='original';queueExports.splice(0);");
await run('downloadQueue()');
assert.equal(run('queueExports.every(item=>item.format==="original")'),true);
context.groupWork=structuredClone(packWork(run('workModel()')));
run('hydrateWork(groupWork)');
assert.equal(run("$('batch-output-format').value"),'original');
run("$('batch-output-format').value='kepub';groupFailure=true;");
await run('downloadQueue()');
assert.equal(run('activeEntry.stage'),'error');
assert.equal(run('books.find(item=>item.id==="Toplu B").stage'),'ready');
assert.match(run("$('status').textContent"),/1 kitap hata nedeniyle/);
const downloadsBeforeCancel=run('queueDownloads.length');
run('groupFailure=false;groupCancel=true;');
await run('downloadQueue()');
assert.equal(run('queueDownloads.length'),downloadsBeforeCancel);
console.log('Shared KEPUB/original/per-book ZIP modes, selection scope, preserved edits/covers/preferences, restore, output errors and cancellation passed.');

run(`
activeEntry=null;books.splice(0);file=current=prepared=null;
const editionBook=entry('Baskı');
editionBook.current.metadata.isbn='9786255539007';editionBook.current.metadata.publisher='Özgün yayınevi';
books.push(editionBook);activateBook(editionBook);
api=async()=>new Response(JSON.stringify({matches:[{providerId:'kitapyurdu:711075',title:'Başka baskı',authors:['Yazar'],publisher:'Yeni yayınevi',isbn13:'9786052957929',description:'Kaynak açıklaması',url:'https://www.kitapyurdu.com/kitap/baski/711075.html'}],partial:false}),{headers:{'X-Alternative-Editions':'kitapyurdu:711075','X-Isbn-Matches':'','X-Search-Mode':'alternatives','X-Requested-Isbn':'9786255539007'}});
`);
const editionSearch=await run('originalRequestSearch()');
assert.equal(editionSearch.matches[0].alternativeEdition,true);
assert.equal(run("$('search-isbn').value"),'9786255539007');
context.editionSearch=editionSearch;
await run('selectBook(editionSearch.matches[0],null,{loadCover:false})');
run('applyBulk(false)');
assert.equal(run('metadata().isbn'),'9786255539007');
assert.equal(run('metadata().publisher'),'Özgün yayınevi');
assert.equal(run('metadata().description'),'Kaynak açıklaması');
assert.equal(run('coverUsed'),false);
context.editionWork=structuredClone(packWork(run('workModel()')));
run('hydrateWork(editionWork);applyBulk(false);');
assert.equal(run('selected.alternativeEdition'),true);
assert.equal(run('metadata().isbn'),'9786255539007');
run('choices.isbn.use=true;');
assert.equal(run('metadata().isbn'),'9786052957929','Per-field Use remains an explicit override');
console.log('Alternative edition badges, unchanged query ISBN, protected edition fields and resume passed.');

run(`
activeEntry=null;books.splice(0);file=current=prepared=null;
const openLibraryEntry=entry('Open Library');
openLibraryEntry.current.metadata.isbn='9786255539007';
openLibraryEntry.current.metadata.publisher='Özgün yayınevi';
$('queue-search').value='';$('queue-filter').value='all';
books.push(openLibraryEntry);activateBook(openLibraryEntry);
$('source-select').value='openlibrary';
$('batch-source').value='openlibrary';
$('search-isbn').value='9786051981482';
requestSearch=originalRequestSearch;
api=async(path)=>{
  if(!path.startsWith('/web/search?'))throw new Error('Wrong-edition batch must not export');
  const candidate={providerId:'openlibrary:OL32201640M',title:'Sessiz Hasta',
    authors:['Alex Michaelides'],publisher:'Domingo',isbn13:'9786051981482',
    url:'https://openlibrary.org/books/OL32201640M'};
  return new Response(JSON.stringify({matches:[candidate],partial:false}),{
    headers:{'X-Isbn-Matches':candidate.providerId,'X-Search-Mode':'isbn','X-Searched-Sources':'openlibrary'}
  });
};
`);
const openLibrarySearch=await run('requestSearch()');
assert.deepEqual(Array.from(openLibrarySearch.exact),[]);
assert.equal(openLibrarySearch.matches[0].alternativeEdition,true);
assert.equal(openLibrarySearch.trail,'Open Library');
await run('findBatchMetadata()');
assert.equal(run('activeEntry.stage'),'review');
assert.match(run('activeEntry.message'),/Olası başka baskı/);
context.openLibrarySearch=openLibrarySearch;
await run('selectBook(openLibrarySearch.matches[0],null);');
run('applyBulk(false)');
assert.equal(run('metadata().isbn'),'9786255539007');
assert.equal(run('metadata().publisher'),'Özgün yayınevi');
assert.equal(run('coverUsed'),false);
context.openLibraryWork=structuredClone(packWork(run('workModel()')));
run('hydrateWork(openLibraryWork)');
assert.equal(run('selected.alternativeEdition'),true);
assert.equal(run("$('source-select').value"),'openlibrary');
assert.equal(run("$('batch-source').value"),'openlibrary');
assert.equal(run("$('match-link').href"),'https://openlibrary.org/books/OL32201640M');
assert.equal(run("isbnStem('6051981489')"),run("isbnStem('9786051981482')"));
console.log('Open Library comparison uses the uploaded ISBN, with batch review and saved source choices.');

const archive = await createBookZip([
  {name:'Şehit-kunye.epub',blob:new Blob(['first EPUB'])},
  {name:'Şehit-kunye.epub',blob:new Blob(['second EPUB'])},
  {name:'Şehit-kunye.kepub.epub',blob:new Blob(['Kobo EPUB'])},
]);
if (process.argv[2]) await writeFile(process.argv[2], new Uint8Array(await archive.arrayBuffer()));
await assert.rejects(createBookZip([]));
await assert.rejects(createBookZip([{name:'big.epub',blob:{size:0x100000000}}]));
console.log('UTF-8 EPUB/KEPUB ZIP and classic ZIP size bounds passed.');
