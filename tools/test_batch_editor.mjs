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
  addEventListener() {}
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
for (const name of ['dates.js', 'queue.js']) {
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

const archive = await createBookZip([
  {name:'Şehit-kunye.epub',blob:new Blob(['first EPUB'])},
  {name:'Şehit-kunye.epub',blob:new Blob(['second EPUB'])},
  {name:'Şehit-kunye.kepub.epub',blob:new Blob(['Kobo EPUB'])},
]);
if (process.argv[2]) await writeFile(process.argv[2], new Uint8Array(await archive.arrayBuffer()));
await assert.rejects(createBookZip([]));
await assert.rejects(createBookZip([{name:'big.epub',blob:{size:0x100000000}}]));
console.log('UTF-8 EPUB/KEPUB ZIP and classic ZIP size bounds passed.');
