const FIELD_NAMES = ['title','authors','translators','publisher','series_name','series_index','isbn','published_date','language','tags','description'];
const SOURCE_NAMES = ['auto','all','kitapyurdu','kitapsec','openlibrary'];
const invalid = () => new Error('Kaydedilmiş çalışma eksik veya bu sürümle uyumsuz. Kaydı silip yeni çalışma başlatabilirsin.');
function text(value, max = 50000) {
  if (value == null) return '';
  if (typeof value !== 'string' || value.length > max) throw invalid();
  return value;
}
function enumValue(value, allowed, fallback) {
  if (value == null) return fallback;
  if (!allowed.includes(value)) throw invalid();
  return value;
}
function binary(value, max) {
  if (value == null) return null;
  if (!(value instanceof Blob) || value.size > max) throw invalid();
  return value;
}
function metadata(value) {
  if (!value || typeof value !== 'object') throw invalid();
  return Object.fromEntries(FIELD_NAMES.map(key => {
    if (key === 'tags' && value[key] == null) return [key, null]; // Older snapshots need an explicit local-file re-read.
    if (['authors','translators','tags'].includes(key)) {
      const people = value[key] ?? [];
      if (!Array.isArray(people) || people.length > 1000) throw invalid();
      return [key, people.map(person => text(person, 1000))];
    }
    return [key, text(value[key])];
  }));
}
function imageInfo(value) {
  if (!value) return null;
  const result = {};
  for (const key of ['width','height','bytes']) {
    if (!Number.isFinite(value[key]) || value[key] < 0) throw invalid();
    result[key] = value[key];
  }
  result.format = text(value.format, 20);
  return result;
}
function currentBook(value) {
  if (!value) return null;
  const cover = text(value.cover, 8 * 1024 * 1024);
  if (cover && !/^data:image\/(?:png|jpeg);base64,[a-zA-Z0-9+/=]+$/.test(cover)) throw invalid();
  return {metadata: metadata(value.metadata), cover: cover || null,
    cover_info: imageInfo(value.cover_info), cover_sha256: text(value.cover_sha256, 64),
    can_replace_cover: value.can_replace_cover !== false,
    epub_version: text(value.epub_version, 20),
    input_format: enumValue(value.input_format, ['epub','kepub'], 'epub')};
}
function edition(value) {
  if (!value) return null;
  const url = new URL(value.url);
  if (url.protocol !== 'https:' || !['www.kitapyurdu.com','www.kitapsec.com','openlibrary.org'].includes(url.hostname)) throw invalid();
  return {providerId: text(value.providerId, 200), url: url.href, title: text(value.title, 1000),
    alternativeEdition: Boolean(value.alternativeEdition), isbn13: text(value.isbn13, 64), isbn10: text(value.isbn10, 64),
    authors: (value.authors || []).map(person => text(person, 1000)),
    publisher: text(value.publisher, 1000), pages: Number.isFinite(value.pages) ? value.pages : null};
}
function editor(value) {
  if (!value) return null;
  const fields = Object.fromEntries(FIELD_NAMES.map(key => {
    const field = value.fields?.[key];
    if (key === 'tags' && !field) return [key, {value:'',choice:{use:false,manual:false,offered:false}}];
    if (!field || !field.choice) throw invalid();
    return [key, {value: text(field.value), choice: {
      use: Boolean(field.choice.use), manual: Boolean(field.choice.manual), offered: Boolean(field.choice.offered),
    }}];
  }));
  const result = {fields, rawDate: text(value.rawDate, 64), selected: edition(value.selected),
    differenceOnly: Boolean(value.differenceOnly),
    coverBlob: binary(value.coverBlob, 5 * 1024 * 1024), coverId: text(value.coverId, 200),
    coverHash: text(value.coverHash, 64), coverInfo: imageInfo(value.coverInfo),
    manualCover: binary(value.manualCover, 5 * 1024 * 1024), manualInfo: imageInfo(value.manualInfo),
    manualHash: text(value.manualHash, 64), coverCandidate: enumValue(value.coverCandidate, ['manual','source'], 'source'),
    coverUsed: Boolean(value.coverUsed), outputFormat: enumValue(value.outputFormat, ['original','kepub'], 'original'),
    upgrade: Boolean(value.upgrade), search: {
      source: enumValue(value.search?.source, SOURCE_NAMES, 'auto'),
      isbn: text(value.search?.isbn, 64), query: text(value.search?.query, 500), author: text(value.search?.author, 300),
    }};
  if (result.coverUsed && !(result.coverCandidate === 'manual' ? result.manualCover : result.coverBlob)) throw invalid();
  return result;
}

// Explicit projection: credentials, mail challenges, blob URLs and prepared outputs never enter the record.
export function packWork(model) {
  if (!model || !Array.isArray(model.items) || model.items.length > 500 ||
      (model.schema != null && ![1,2,3].includes(model.schema))) throw invalid();
  const ids = new Set();
  const items = model.items.map(item => {
    const id = text(item.id, 100);
    if (!id || ids.has(id)) throw invalid();
    ids.add(id);
    const current = currentBook(item.current);
    const file = current ? binary(item.file, 50 * 1024 * 1024) : new Blob([]);
    if (!file) throw invalid();
    const contentEdits = (item.contentEdits ?? []).map(edit => {
      const kind = enumValue(edit?.kind, ['repair','typography']);
      const blob = binary(edit?.blob, 50 * 1024 * 1024);
      if (!kind || !blob) throw invalid();
      return {kind, blob, summary:text(edit.summary,1000)};
    });
    return {id, file, fileName: text(item.fileName || item.file.name, 1000),
      repairFile:binary(item.repairFile,50 * 1024 * 1024),repairSummary:text(item.repairSummary,1000),skipped:Boolean(item.skipped),
      current, editor: editor(item.editor), checked: Boolean(item.checked), contentEdits,
      stage: enumValue(item.stage, ['ready','review','error','processing'], 'review') === 'processing' ? 'review' : item.stage || 'review',
      message: text(item.message, 2000)};
  });
  const savedAt = model.savedAt ?? Date.now();
  if (!Number.isFinite(savedAt)) throw invalid();
  return {schema: 3, savedAt, items,
    activeId: ids.has(model.activeId) ? model.activeId : null,
    view: enumValue(model.view, ['books','edit','health','send'], 'books'),
    target: enumValue(model.target, ['reader','email','kindle'], 'reader'),
    query: text(model.query, 1000), filter: enumValue(model.filter, ['all','ready','review','error'], 'all'),
    batch: {source: enumValue(model.batch?.source, SOURCE_NAMES, 'auto'),
      outputFormat: enumValue(model.batch?.outputFormat, ['per-book','original','kepub'], 'per-book'),
      emptyOnly: Boolean(model.batch?.emptyOnly), cover: Boolean(model.batch?.cover),
      fields: FIELD_NAMES.filter(key => model.batch?.fields?.includes(key))}};
}

function openDatabase(factory) {
  return new Promise((resolve, reject) => {
    if (!factory) {reject(new Error('Bu tarayıcıda çalışma kaydı kullanılamıyor.')); return;}
    let abandoned = false;
    const request = factory.open('kunye-saved-work', 1);
    request.onupgradeneeded = () => request.result.createObjectStore('work');
    request.onerror = () => reject(request.error || new Error('Tarayıcı kaydı açılamadı.'));
    request.onblocked = () => {abandoned = true; reject(new Error('Kaydı açmak için diğer Künye sekmesini kapatıp tekrar dene.'));};
    request.onsuccess = () => {
      if (abandoned) request.result.close();
      else resolve(request.result);
    };
  });
}

async function transaction(mode, operation, factory) {
  const db = await openDatabase(factory);
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction('work', mode);
      let value;
      tx.oncomplete = () => resolve(value);
      tx.onabort = () => reject(tx.error || new Error('Çalışma kaydı tamamlanamadı.'));
      tx.onerror = () => {}; // Abort supplies the final result; request success is not a commit.
      const request = operation(tx.objectStore('work'));
      request.onsuccess = () => {value = request.result;};
    });
  } finally {db.close();}
}
export async function readWork(factory = globalThis.indexedDB) {
  const value = await transaction('readonly', store => store.get('current'), factory);
  return value == null ? null : packWork(value);
}
export async function writeWork(model, factory = globalThis.indexedDB) {
  const record = packWork(model);
  await transaction('readwrite', store => store.put(record, 'current'), factory);
  return record;
}
export async function deleteWork(factory = globalThis.indexedDB) {
  await transaction('readwrite', store => store.delete('current'), factory);
}
