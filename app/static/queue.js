'use strict';

const books = [];
const editorViews = ['books', 'edit', 'health', 'send'];
let activeEntry = null;
let batchRunning = false;
let batchStopped = false;
let searchResults = null;
let editorView = 'books';
let deliveryTarget = 'reader';

function captureFields() {
  return Object.fromEntries(fields.map(id => [id, {
    value: $(id).value,
    choice: {...choices[id]},
  }]));
}

function saveActiveBook() {
  if (!activeEntry || !file) return;
  activeEntry.editor = {
    fields: captureFields(), rawDate, selected, prepared, differenceOnly,
    coverUrl, coverId, coverHash, coverInfo, coverBlob, restoredSourceCover,
    manualCover, manualUrl, manualInfo, manualHash, coverCandidate, coverUsed,
    searchResults,
    search: {
      source: $('source-select').value,
      isbn: $('search-isbn').value,
      query: $('search-title').value,
      author: $('search-author').value,
    },
    outputFormat: $('output-format').value,
    upgrade: $('upgrade-epub3').checked,
  };
}

function restoreFields(saved) {
  for (const [id, field] of Object.entries(saved)) {
    $(id).value = field.value;
    Object.assign(choices[id], field.choice);
  }
}

function activateBook(entry) {
  if (!entry?.current || entry === activeEntry) return;
  saveActiveBook();
  clearCodeJob('Kitap değişti. Bu dosya için yeni kod al.');
  mailRequest = null;
  loadNumber++;
  activeEntry = entry;
  $('tag-entry').value = '';
  file = entry.file;
  current = entry.current;
  coverLoading = false;
  const saved = entry.editor;
  selected = saved?.selected || null;
  prepared = saved?.prepared || null;
  differenceOnly = saved?.differenceOnly || false;
  coverUrl = saved?.coverUrl || null;
  coverId = saved?.coverId || null;
  coverHash = saved?.coverHash || null;
  coverInfo = saved?.coverInfo || null;
  coverBlob = saved?.coverBlob || null;
  restoredSourceCover = saved?.restoredSourceCover || false;
  manualCover = saved?.manualCover || null;
  manualUrl = saved?.manualUrl || null;
  manualInfo = saved?.manualInfo || null;
  manualHash = saved?.manualHash || null;
  coverCandidate = saved?.coverCandidate || 'source';
  coverUsed = saved?.coverUsed || false;
  searchResults = saved?.searchResults || null;
  for (const id of fields) {
    Object.assign(choices[id], {use: false, manual: false, offered: false});
    setInput(id, original(id));
  }
  if (saved) {
    restoreFields(saved.fields);
    rawDate = saved.rawDate;
  }
  $('source-select').value = saved?.search.source || 'auto';
  $('source-label').textContent = sourceNames[$('source-select').value];
  $('search-isbn').value = saved?.search.isbn ?? current.metadata.isbn ?? '';
  $('search-title').value = saved?.search.query ?? current.metadata.title ?? '';
  $('search-author').value = saved?.search.author ?? (current.metadata.authors || []).join(' ');
  $('output-format').value = saved?.outputFormat || 'original';
  $('upgrade-epub3').checked = saved?.upgrade || false;
  $('metadata-fields').disabled = false;
  $('dropzone').hidden = true;
  $('book-preview').hidden = false;
  $('book-title').textContent = current.metadata.title || file.name;
  $('filename').textContent = file.name;
  document.body.classList.add('has-book');
  $('version').textContent = (current.input_format === 'kepub' ? 'KEPUB · ' : '') + 'EPUB ' + current.epub_version;
  for (const id of ['book-thumb', 'current-cover']) {
    $(id).hidden = !current.cover;
    if (current.cover) $(id).src = current.cover;
    else $(id).removeAttribute('src');
  }
  $('no-current-cover').hidden = Boolean(current.cover);
  $('current-cover-info').textContent = imageLabel(current.cover_info);
  for (const [id, url] of [['found-cover', coverUrl], ['manual-cover-image', manualUrl]]) {
    if (url) $(id).src = url;
    else $(id).removeAttribute('src');
  }
  renderMatch();
  renderSearchResults(searchResults);
  if (entry.sourceReport) renderReport($('source-report'), entry.sourceReport);
  else $('source-report').replaceChildren(node('p', 'Raporu görmek için kitabı kontrol et.', 'hint'));
  renderSourceHealth();
  renderHealthTarget('source');
  if (prepared) showPreparedReport();
  updateFormat();
}

function entryTitle(entry) {
  const field = entry.editor?.fields.title;
  return (field?.choice.use ? field.value : entry.current?.metadata.title) || entry.file.name;
}

function queueText(value) {
  return String(value || '').normalize('NFC').toLocaleLowerCase('tr-TR').trim();
}

function visibleBooks() {
  const query = queueText($('queue-search').value);
  const state = $('queue-filter').value || 'all';
  return books.filter(entry => {
    const authors = entry.editor?.fields.authors;
    const author = authors?.choice.use ? authors.value : (entry.current?.metadata.authors || []).join(' ');
    return (!query || queueText([entryTitle(entry), author, entry.file.name].join(' ')).includes(query)) &&
      (state === 'all' || entry.stage === state);
  });
}

function blankField(value) {
  return Array.isArray(value) ? value.every(item => !String(item).trim()) : !String(value ?? '').trim();
}

function makeQueueRow(entry) {
  const row = node('div', undefined, 'queue-row');
  row.dataset.bookId = entry.id;
  const check = node('input');
  check.type = 'checkbox';
  check.setAttribute('aria-label', 'Seç: ' + entry.file.name);
  check.addEventListener('change', () => {entry.checked = check.checked; renderQueue();});
  const button = node('button', undefined, 'queue-book');
  button.type = 'button';
  const title = node('strong');
  const detail = node('span');
  const description = node('span', undefined, 'queue-description');
  const author = node('span', undefined, 'queue-author');
  description.append(title, node('small', entry.file.name, 'queue-filename'), author, detail);
  if (entry.current?.cover) {
    const thumbnail = node('img');
    thumbnail.src = entry.current.cover;
    thumbnail.alt = '';
    button.append(thumbnail);
  }
  button.append(description);
  button.addEventListener('click', () => {
    if (busy) return;
    activateBook(entry);
    selectEditorView('edit');
  });
  const remove = node('button', '×', 'queue-remove');
  remove.type = 'button';
  remove.setAttribute('aria-label', 'Listeden kaldır: ' + entry.file.name);
  remove.addEventListener('click', () => {if (!busy) removeBook(entry);});
  row.append(check, button, remove);
  entry.row = {row, check, button, title, author, detail};
  $('book-queue').append(row);
}

function renderQueue() {
  saveActiveBook();
  const valid = books.filter(entry => entry.current);
  const visible = visibleBooks();
  const shownValid = visible.filter(entry => entry.current);
  const checked = shownValid.filter(entry => entry.checked);
  const ready = checked.filter(entry => entry.stage === 'ready');
  $('queue-panel').hidden = !books.length;
  $('batch-controls').hidden = books.length < 2;
  $('queue-summary').textContent = valid.filter(entry => entry.stage === 'ready').length + ' / ' + books.length + ' hazır';
  $('queue-select-all').checked = Boolean(shownValid.length) && checked.length === shownValid.length;
  $('queue-select-all').indeterminate = checked.length > 0 && checked.length < shownValid.length;
  $('queue-select-all').disabled = !shownValid.length || busy;
  $('queue-visible-count').textContent = visible.length + ' / ' + books.length + ' kitap';
  $('queue-empty').hidden = visible.length > 0;
  $('batch-scope').textContent = 'Görünen kitaplardan ' + checked.length + ' seçili · Toplu işlemler bu kitaplara uygulanır.';
  for (const entry of books) {
    if (!entry.row) makeQueueRow(entry);
    const {row, check, button, title, author, detail} = entry.row;
    row.hidden = !visible.includes(entry);
    check.checked = entry.checked;
    check.disabled = !entry.current;
    button.disabled = !entry.current;
    button.setAttribute('aria-current', String(entry === activeEntry));
    row.dataset.stage = entry.stage;
    title.textContent = entryTitle(entry);
    const savedAuthors = entry.editor?.fields.authors;
    author.textContent = (savedAuthors?.choice.use ? savedAuthors.value.split('\n') : entry.current?.metadata.authors || []).filter(Boolean).join(' · ') || 'Yazar bilgisi yok';
    detail.textContent = entry.message + (entry.skipped ? ' · Atlandı' : '');
    detail.title = entry.file.name + ' · ' + entry.message;
  }
  $('batch-fetch').disabled = !checked.length || busy;
  $('batch-download').disabled = !ready.length || busy;
  const batchFormat = batchOutputFormat();
  $('batch-output-format').disabled = busy;
  $('batch-download').textContent = 'Hazır olanları ' + (batchFormat === 'kepub' ? 'KEPUB ' : '') + 'ZIP indir (' + ready.length + ')';
  $('queue-ready').hidden = valid.length < 2;
  $('queue-ready').disabled = !file || busy || (choices.published_date.use && Boolean(KunyeDates.error(inputValue('published_date'))));
  $('queue-skip').hidden = valid.length < 2;
  $('queue-skip').disabled = !file || busy;
  renderBookContext();
}

function renderBookContext() {
  const valid = books.filter(entry => entry.current);
  const index = valid.indexOf(activeEntry);
  $('books-count').textContent = books.length ? '(' + books.length + ')' : '';
  $('selected-book-context').hidden = !file;
  for (const view of editorViews.slice(1)) $('tab-' + view).disabled = !file;
  if (file) {
    const data = metadata();
    $('book-title').textContent = data.title || file.name;
    $('context-authors').textContent = data.authors.join(' · ') || 'Yazar bilgisi yok';
    $('filename').textContent = file.name;
    const cover = coverUsed && chosenCover().ready ? chosenCover().url : current.cover;
    $('book-thumb').hidden = !cover;
    $('context-cover-empty').hidden = Boolean(cover);
    if (cover) $('book-thumb').src = cover;
    else $('book-thumb').removeAttribute('src');
  }
  $('context-position').textContent = index >= 0 ? (index + 1) + ' / ' + valid.length : '';
  $('context-previous').disabled = busy || index <= 0;
  $('context-next').disabled = busy || index < 0 || index >= valid.length - 1;
  $('context-edit').hidden = editorView !== 'books';
  $('context-edit').disabled = busy || !file;
  $('open-reader-preview').disabled = busy || !file;
}

function navigateBook(direction) {
  if (busy) return;
  const valid = books.filter(entry => entry.current);
  const next = valid[valid.indexOf(activeEntry) + direction];
  if (next) activateBook(next);
}

function resetEditor() {
  activeEntry = null;
  $('tag-entry').value = '';
  file = current = selected = prepared = null;
  searchResults = null;
  coverUrl = coverId = coverHash = coverInfo = null;
  coverBlob = null;
  restoredSourceCover = false;
  manualCover = manualUrl = manualInfo = manualHash = null;
  coverUsed = coverLoading = false;
  coverCandidate = 'source';
  loadNumber++;
  for (const id of fields) {
    Object.assign(choices[id], {use: false, manual: false, offered: false});
    setInput(id, '');
  }
  $('metadata-fields').disabled = true;
  $('dropzone').hidden = false;
  $('book-preview').hidden = true;
  renderSourceHealth();
  $('output-format').value = 'original';
  $('upgrade-epub3').checked = false;
  $('current-cover').hidden = true;
  $('no-current-cover').hidden = false;
  document.body.classList.remove('has-book');
  renderMatch();
  renderSearchResults(null);
  clearCodeJob('Kitabını seç, adresini yaz ve Kod al’a bas.');
  selectEditorView('books');
  renderState();
}

function removeBook(entry) {
  saveActiveBook();
  for (const url of [entry.editor?.coverUrl, entry.editor?.manualUrl]) {
    if (url) URL.revokeObjectURL(url);
  }
  entry.row?.row.remove();
  const index = books.indexOf(entry);
  books.splice(index, 1);
  if (activeEntry === entry) {
    activeEntry = null;
    const next = books.find(item => item.current);
    if (next) activateBook(next);
    else resetEditor();
  }
  renderQueue();
}

function startQueueWork(total) {
  batchRunning = true;
  batchStopped = false;
  $('batch-progress').hidden = false;
  $('batch-stop').disabled = false;
  $('batch-meter').max = total;
  $('batch-meter').value = 0;
}

function finishQueueWork() {
  batchRunning = false;
  $('batch-progress').hidden = true;
}

async function queueRequest(work) {
  for (let attempt = 0; ; attempt++) {
    if (batchStopped) throw Object.assign(new Error('Toplu işlem durduruldu.'), {code: 'batch_stopped'});
    try {return await work();}
    catch (error) {
      const retryable = ['provider_rate_limited', 'provider_busy', 'editor_busy'].includes(error.code);
      if (!retryable || attempt >= 3 || !error.retryAfter) throw error;
      let remaining = Math.ceil(error.retryAfter);
      while (remaining > 0 && !batchStopped) {
        status('İstek sınırı için ' + remaining + ' saniye bekleniyor…');
        await new Promise(resolve => setTimeout(resolve, 1000));
        remaining--;
      }
    }
  }
}

async function addBooks(candidates) {
  if (busy || !candidates.length) return;
  await action('Kitaplar okunuyor…', async () => {
    startQueueWork(candidates.length);
    const added = [];
    try {
      for (const [index, candidate] of Array.from(candidates).entries()) {
        if (batchStopped) break;
        const entry = {id: randomRequestId(), file: candidate, current: null, editor: null,
          checked: true, stage: 'review', message: 'Baskı seç veya elle düzenle'};
        status((index + 1) + ' / ' + candidates.length + ' · ' + candidate.name + ' okunuyor…');
        try {
          if (!/\.(?:epub|kepub)$/i.test(candidate.name) || candidate.size > 50 * 1024 * 1024) {
            throw new Error('Dosya başına en fazla 50 MiB EPUB veya KEPUB seç.');
          }
          const form = new FormData();
          form.append('file', candidate);
          entry.current = await queueRequest(async () => (await api('/web/epub/read', {method: 'POST', body: form})).json());
          added.push(entry);
        } catch (error) {
          if (error.code === 'batch_stopped') break;
          entry.stage = 'error';
          entry.checked = false;
          entry.message = error.message;
        }
        books.push(entry);
        $('batch-meter').value = index + 1;
        renderQueue();
      }
      if (added.length) activateBook(added[0]);
      const failed = books.filter(entry => !entry.current).length;
      status(added.length + ' kitap yüklendi.' + (failed ? ' Açılamayan dosyaları listede görebilirsin.' : ''), false, true);
    } finally {finishQueueWork();}
  });
}

async function findBatchMetadata() {
  const targets = visibleBooks().filter(entry => entry.checked && entry.current);
  if (busy || !targets.length) return;
  const originalEntry = activeEntry;
  const source = $('batch-source').value;
  const wanted = fields.filter(id => $('batch-field-' + id).checked);
  const replaceCovers = $('batch-cover').checked;
  const emptyOnly = $('batch-empty-only').checked;
  if (!wanted.length && !replaceCovers) {status('Uygulanacak bir alan seç.', true); return;}
  await action('Seçilen kitaplar aranıyor…', async () => {
    startQueueWork(targets.length);
    try {
      for (const [index, entry] of targets.entries()) {
        if (batchStopped) break;
        activateBook(entry);
        entry.stage = 'processing';
        entry.message = 'Aranıyor…';
        renderQueue();
        status((index + 1) + ' / ' + targets.length + ' · ' + entryTitle(entry));
        try {
          const data = await queueRequest(() => requestSearch(source));
          searchResults = data;
          renderSearchResults(data);
          const exact = data.matches.filter(book => data.exact.includes(book.providerId));
          if (exact.length !== 1) {
            entry.stage = 'review';
            entry.message = data.alternatives?.length ? 'Kontrol et · Olası başka baskı' : data.matches.length ? 'Kontrol et · Baskını seç' :
              data.partial ? 'Elle düzenle · Kaynaklara erişilemedi' : 'Elle düzenle · Eşleşme bulunamadı';
            saveActiveBook();
            continue;
          }
          const preserved = captureFields();
          const date = rawDate;
          await selectBook(exact[0], null, {batch: true, loadCover: replaceCovers, preserveCover: !replaceCovers});
          for (const id of fields) {
            const effective = preserved[id].choice.use ? preserved[id].value : original(id);
            if (!wanted.includes(id) || preserved[id].choice.manual || (emptyOnly && !blankField(effective))) {
              restoreFields({[id]: preserved[id]});
              if (id === 'published_date') rawDate = date;
            } else if (choices[id].offered) choices[id].use = true;
          }
          if (emptyOnly && choices.series_index.use && !choices.series_index.manual) {
            const series = exact[0].series?.[0]?.series;
            if (!metadata().series_name || queueText(metadata().series_name) !== queueText(series)) {
              restoreFields({series_index: preserved.series_index});
            }
          }
          if (replaceCovers && coverId && !manualCover) {
            coverCandidate = 'source';
            coverUsed = true;
          }
          invalidate();
          await queueRequest(() => prepareBook($('output-format').value));
          markReady();
          if (entry.stage === 'ready' && replaceCovers && exact[0].cover && !coverId) {
            entry.message += ' · Kaynak kapağı alınamadı, mevcut kapak korundu';
          }
        } catch (error) {
          entry.stage = error.code === 'batch_stopped' ? 'review' : 'error';
          entry.message = error.code === 'batch_stopped' ? 'İşlem durduruldu' : error.message;
          if (error.code === 'batch_stopped') break;
        } finally {
          saveActiveBook();
          $('batch-meter').value = index + 1;
          renderQueue();
        }
      }
    } finally {
      if (originalEntry) activateBook(originalEntry);
      finishQueueWork();
    }
    status(batchStopped ? 'Toplu işlem durduruldu. Hazırlanan kitaplar listede.' : 'Arama tamamlandı. Hazır kitapları ZIP olarak indirebilirsin.', false, true);
  });
}

function blocksBatchExport(report) {
  if (!report.errors) return false;
  // A missing anchor leaves the destination chapter in the book. Keep blocking
  // other errors, including any that were omitted from a truncated report.
  const brokenAnchors = report.issues.filter(issue =>
    issue.severity === 'error' && issue.code === 'broken_anchor').length;
  return brokenAnchors !== report.errors;
}

function markReady() {
  if (!activeEntry || !prepared) return;
  const report = prepared.data.report;
  const blocked = blocksBatchExport(report);
  activeEntry.stage = blocked ? 'error' : 'ready';
  activeEntry.message = blocked ? 'Kontrol et · Dosya kontrolünde hata var' :
    report.errors ? 'Hazır · ' + report.errors + ' kopuk bölüm bağlantısı' :
    report.warnings ? 'Hazır · ' + report.warnings + ' dosya uyarısı' : 'Hazır';
  if (!blocked) activeEntry.skipped = false;
  saveActiveBook();
}

function nextPendingBook() {
  const index = books.indexOf(activeEntry);
  return [...books.slice(index + 1), ...books.slice(0, index)].find(entry => entry.current && entry.stage !== 'ready' && !entry.skipped);
}

function skipBook() {
  if (busy || !activeEntry) return;
  saveActiveBook();
  activeEntry.skipped = true;
  const next = nextPendingBook();
  if (next) activateBook(next);
  else selectEditorView('books');
  renderQueue();
  status(next ? 'Kitap atlandı; düzenlemelerin ve hata kaydı listede duruyor. Sıradaki kitaba geçildi.' : 'Atlanan kitap listede duruyor. Diğer hazır kitapları ZIP olarak indirebilirsin.', false, true);
}

async function readyAndNext() {
  if (busy || !file) return;
  let focusTarget;
  await action('Kitap hazırlanıyor…', async () => {
    await prepareBook($('output-format').value);
    markReady();
    if (activeEntry.stage !== 'ready') {
      selectEditorView('health');
      renderHealthTarget('output');
      status('Kitap hazır değil. Bulguları incele veya Bu kitabı atla ile devam et.', true);
      focusTarget = $('health-title');
      return;
    }
    const linkNotice = prepared.data.report.errors ? ' Kitapta kopuk bölüm bağlantısı var.' : '';
    const next = books.slice(books.indexOf(activeEntry) + 1).find(entry => entry.current && !entry.skipped);
    if (next) {
      activateBook(next);
      selectEditorView('edit');
      focusTarget = $('book-title');
    } else {
      selectEditorView('books');
      focusTarget = $('tab-books');
    }
    status('Kitap hazırlandı.' + linkNotice + (next ? ' “' + entryTitle(next) + '” düzenlemeye açıldı.' :
      ' Listenin sonuna geldin. Hazır kitapları ZIP olarak indirebilirsin.'), false, true);
  });
  if (focusTarget) {
    $('workspace').scrollIntoView?.({block:'start'});
    focusTarget.focus({preventScroll:true});
  }
}

function batchOutputFormat() {
  const value = $('batch-output-format').value;
  return ['original', 'kepub'].includes(value) ? value : 'per-book';
}

async function downloadQueue() {
  const targets = visibleBooks().filter(entry => entry.checked && entry.stage === 'ready');
  if (busy || !targets.length) return;
  const batchFormat = batchOutputFormat();
  const originalEntry = activeEntry;
  saveActiveBook();
  await action('ZIP hazırlanıyor…', async () => {
    startQueueWork(targets.length);
    const outputs = [];
    let booksWithBrokenLinks = 0;
    try {
      for (const [index, entry] of targets.entries()) {
        if (batchStopped) break;
        activateBook(entry);
        try {
          const outputFormat = batchFormat === 'per-book' ? $('output-format').value : batchFormat;
          status((index + 1) + ' / ' + targets.length + ' · ' + entryTitle(entry) + (outputFormat === 'kepub' ? ' · KEPUB hazırlanıyor…' : ' · Hazırlanıyor…'));
          const result = await queueRequest(() => prepareBook(outputFormat));
          const report = result.data.report;
          if (blocksBatchExport(report)) throw new Error('Hazırlanan dosyada ' + report.errors + ' hata var. Kitabı kontrol et veya onarmayı dene.');
          if (report.errors) {
            booksWithBrokenLinks++;
            entry.message = 'Hazır · ' + report.errors + ' kopuk bölüm bağlantısı';
          }
          outputs.push({name: result.name, blob: result.blob});
        } catch (error) {
          entry.stage = error.code === 'batch_stopped' ? 'review' : 'error';
          entry.message = error.message;
          if (error.code === 'batch_stopped') break;
        } finally {
          saveActiveBook();
          $('batch-meter').value = index + 1;
        }
      }
      if (batchStopped) {
        status('ZIP hazırlama durduruldu. Hazır kitaplar listede.', false, true);
        return;
      }
      if (!outputs.length) throw new Error('ZIP için hazırlanmış kitap bulunamadı.');
      const {createBookZip} = await import('/assets/zip.js?v=' + document.body.dataset.assetTag);
      const archive = await createBookZip(outputs, (done, total) => {
        if (batchStopped) throw Object.assign(new Error('ZIP hazırlama durduruldu.'), {code: 'batch_stopped'});
        status(done + ' / ' + total + ' · ZIP paketleniyor…');
      });
      downloadBlob(archive, 'Kunye-kitaplar.zip');
      const failed = targets.filter(entry => entry.stage === 'error').length;
      status(outputs.length + ' kitap ' + (batchFormat === 'kepub' ? 'KEPUB ' : '') + 'ZIP olarak indirildi.' +
        (booksWithBrokenLinks ? ' ' + booksWithBrokenLinks + ' kitap kopuk bölüm bağlantılarıyla eklendi.' : '') +
        (failed ? ' ' + failed + ' kitap hata nedeniyle eklenmedi; listeden inceleyebilirsin.' : ''), false, true);
    } catch (error) {
      if (error.code === 'batch_stopped') status(error.message, false, true);
      else throw error;
    } finally {
      if (originalEntry) activateBook(originalEntry);
      finishQueueWork();
    }
  });
}

function selectEditorView(view) {
  if (!editorViews.includes(view) || (view !== 'books' && !file)) return;
  editorView = view;
  $('workspace').dataset.view = view;
  for (const key of editorViews) {
    $(key + '-pane').hidden = view !== key;
    $('tab-' + key).setAttribute('aria-selected', String(view === key));
    $('tab-' + key).tabIndex = view === key ? 0 : -1;
  }
  $('action-bar').hidden = view === 'books';
  $('output-options').hidden = view === 'books' || view === 'health';
  renderBookContext();
}

function selectDeliveryTarget(target) {
  deliveryTarget = target;
  if (target !== 'reader' && target !== mailMode) {
    mailMode = target;
    clearCodeJob('Gönderim seçimi değişti. Bu hedef için yeni kod al.');
  }
  $('reader-pane').hidden = target !== 'reader';
  $('email-pane').hidden = target === 'reader';
  $('email-pane').setAttribute('aria-labelledby', 'mode-' + (target === 'reader' ? mailMode : target));
  $('kindle-target').hidden = mailMode !== 'kindle';
  $('kindle-guide').hidden = target !== 'kindle';
  $('email-title').textContent = mailMode === 'email' ? 'E-postama gönder' : 'Kindle’a gönder';
  $('verification-label').textContent = mailMode === 'email' ? 'E-posta adresin' : 'Okuyabildiğin e-posta adresi';
  $('verification-hint').textContent = mailMode === 'email' ? 'Kod ve düzenlenen kitap bu adrese gelir.' : 'Kod bu adrese gelir. Kitap aşağıdaki Kindle adresine gönderilir.';
  markAddress('code-recipient', '');
  for (const key of ['reader', 'email', 'kindle']) {
    $('mode-' + key).setAttribute('aria-selected', String(target === key));
    $('mode-' + key).tabIndex = target === key ? 0 : -1;
  }
}

function bindTabKeys(ids, select) {
  for (const id of ids) {
    $(id).addEventListener('keydown', event => {
      const enabled = ids.filter(key => !$(key).disabled);
      const index = enabled.indexOf(id);
      let next;
      if (event.key === 'ArrowRight') next = (index + 1) % enabled.length;
      else if (event.key === 'ArrowLeft') next = (index - 1 + enabled.length) % enabled.length;
      else if (event.key === 'Home') next = 0;
      else if (event.key === 'End') next = enabled.length - 1;
      else return;
      event.preventDefault();
      select(enabled[next]);
      $(enabled[next]).focus();
    });
  }
}

function renderBatchCoverHint() {
  $('batch-cover-hint').textContent = $('batch-cover').checked ? 'Bulunan kaynak kapakları seçilen kitaplarda kullanılacak.' : 'Mevcut kapaklar korunur. Kapak tercihini her kitapta ayrıca değiştirebilirsin.';
}

function installQueue() {
  for (const id of fields) {
    const label = node('label');
    const check = node('input');
    check.type = 'checkbox';
    check.checked = true;
    check.id = 'batch-field-' + id;
    label.append(check, document.createTextNode(' ' + labels[id]));
    $('batch-fields').append(label);
  }
  $('queue-select-all').addEventListener('change', event => {
    for (const entry of visibleBooks()) entry.checked = Boolean(entry.current) && event.target.checked;
    renderQueue();
  });
  $('queue-search').addEventListener('input', renderQueue);
  $('queue-filter').addEventListener('change', renderQueue);
  $('queue-reset-filter').addEventListener('click', () => {
    $('queue-search').value = '';
    $('queue-filter').value = 'all';
    renderQueue();
  });
  $('batch-cover').addEventListener('change', renderBatchCoverHint);
  $('batch-fetch').addEventListener('click', findBatchMetadata);
  $('batch-download').addEventListener('click', downloadQueue);
  $('batch-output-format').addEventListener('change', renderQueue);
  $('queue-ready').addEventListener('click', readyAndNext);
  $('queue-skip').addEventListener('click', skipBook);
  $('batch-stop').addEventListener('click', () => {
    batchStopped = true;
    $('batch-stop').disabled = true;
    status('İşlem durduruluyor…');
  });
  for (const view of editorViews) $('tab-' + view).addEventListener('click', () => {
    selectEditorView(view);
    if (view === 'health' && healthTarget === 'source' && !activeEntry?.sourceReport) checkWorkingBook();
  });
  $('context-previous').addEventListener('click', () => navigateBook(-1));
  $('context-next').addEventListener('click', () => navigateBook(1));
  $('context-edit').addEventListener('click', () => selectEditorView('edit'));
  $('add-more-books').addEventListener('click', () => $('file').click());
  for (const target of ['reader', 'email', 'kindle']) $('mode-' + target).addEventListener('click', () => selectDeliveryTarget(target));
  bindTabKeys(editorViews.map(view => 'tab-' + view), id => selectEditorView(id.slice(4)));
  bindTabKeys(['mode-reader', 'mode-email', 'mode-kindle'], id => selectDeliveryTarget(id.slice(5)));
  selectEditorView('books');
}
