'use strict';
let savedWork = null;
let workBusy = false;
function workStore() {return import('/assets/work-store.js?v=' + document.body.dataset.assetTag);}
function workMessage(text, error = false) {
  $('work-status').textContent = text;
  $('work-status').classList.toggle('error', error);
}
function workTime(record) {
  return new Date(record.savedAt).toLocaleString('tr-TR', {dateStyle:'short',timeStyle:'short'});
}
function workModel() {
  saveActiveBook();
  return {items: books, activeId: activeEntry?.id, view: editorView, target: deliveryTarget,
    query: $('queue-search').value, filter: $('queue-filter').value,
    batch: {source: $('batch-source').value, outputFormat: batchOutputFormat(), emptyOnly: $('batch-empty-only').checked,
      cover: $('batch-cover').checked, fields: fields.filter(key => $('batch-field-' + key).checked)}};
}
function revokeBookImages() {
  saveActiveBook();
  for (const entry of books) for (const url of [entry.editor?.coverUrl, entry.editor?.manualUrl]) {
    if (url) URL.revokeObjectURL(url);
  }
}
function hydrateWork(record) {
  // Validation and construction finish before replacing the currently open work.
  const restored = record.items.map(item => {
    const entry = {...item, file: new File([item.file], item.fileName, {type:'application/epub+zip'})};
    if (item.editor) {
      entry.editor = {...item.editor, prepared:null, searchResults:null,
        coverUrl:item.editor.coverBlob ? URL.createObjectURL(item.editor.coverBlob) : null,
        manualUrl:item.editor.manualCover ? URL.createObjectURL(item.editor.manualCover) : null,
        restoredSourceCover:Boolean(item.editor.coverBlob)};
    }
    return entry;
  });
  revokeBookImages();
  books.splice(0, books.length, ...restored);
  activeEntry = null;
  $('book-queue').replaceChildren();
  resetEditor();
  $('queue-search').value = record.query;
  $('queue-filter').value = record.filter;
  $('batch-source').value = record.batch.source;
  $('batch-output-format').value = record.batch.outputFormat || 'per-book';
  $('batch-empty-only').checked = record.batch.emptyOnly;
  $('batch-cover').checked = record.batch.cover;
  renderBatchCoverHint();
  for (const key of fields) $('batch-field-' + key).checked = record.batch.fields.includes(key);
  const entry = books.find(item => item.id === record.activeId && item.current) || books.find(item => item.current);
  if (entry) activateBook(entry);
  selectDeliveryTarget(record.target);
  selectEditorView(entry ? record.view : 'books');
  clearCodeJob('Çalışma geri yüklendi. Göndermek için bu dosyaya yeni kod al.');
  $('token').value = '';
  $('mail-key').value = '';
  $('mail-code').value = '';
  $('verification-email').value = '';
  $('code-recipient').value = '';
  $('mail-recipient').value = '';
  $('reader-code').value = '';
  renderState();
  status(books.length + ' kitap geri yüklendi. Seçimlerini gözden geçirip devam edebilirsin.');
}
async function saveWorkHere() {
  if (busy || workBusy) return;
  if (!books.length) {workMessage('Kaydetmek için önce kitap yükle.'); return;}
  workBusy = true;
  $('work-save').disabled = true;
  workMessage('Çalışma bu tarayıcıya kaydediliyor…');
  try {
    const {writeWork} = await workStore();
    savedWork = await writeWork(workModel());
    $('work-delete').disabled = false;
    $('work-resume-prompt').hidden = true;
    workMessage(savedWork.items.length + ' kitap kaydedildi · ' + workTime(savedWork) + '. Sonraki değişiklikler için yeniden Kaydet.');
  } catch (error) {
    workMessage(error.name === 'QuotaExceededError' ? 'Tarayıcı alanı yetersiz. Kayıt tamamlanmadı; önceki kayıt korunur. Daha küçük bir grupla dene.' : 'Kaydedilemedi: ' + error.message, true);
  } finally {workBusy = false; $('work-save').disabled = false;}
}
async function resumeWorkHere() {
  if (busy || workBusy || !savedWork) return;
  workBusy = true;
  $('workspace').inert = true;
  $('action-bar').inert = true;
  batchStopped = false;
  try {
    const {packWork} = await workStore();
    const record = packWork(savedWork);
    await migrateWorkTags(record);
    hydrateWork(record);
    $('work-resume-prompt').hidden = true;
    workMessage('Çalışma geri yüklendi · ' + workTime(savedWork) + '. Gönderim kodları ve anahtarlar yeniden girilir.');
  } catch (error) {workMessage(error.message, true);}
  finally {workBusy = false; $('workspace').inert = false; $('action-bar').inert = false;}
}
async function migrateWorkTags(record) {
  for (const entry of record.items) {
    if (!entry.current || entry.current.metadata.tags !== null) continue;
    workMessage('Eski kayıttaki etiketler özgün kitap dosyalarından okunuyor…');
    const form = new FormData();form.append('file',entry.file,entry.fileName);
    const data = await queueRequest(async () => (await api('/web/epub/read',{method:'POST',body:form})).json());
    if (!Array.isArray(data.metadata?.tags)) throw new Error('Eski kayıttaki etiketler okunamadı. Bağlantını kontrol edip yeniden Devam et.');
    entry.current.metadata.tags = data.metadata.tags;
    if (entry.editor) entry.editor.fields.tags = {value:data.metadata.tags.join('\n'),choice:{use:false,manual:false,offered:false}};
  }
}
async function eraseWorkHere() {
  if (busy || workBusy) return;
  workBusy = true;
  try {
    const {deleteWork} = await workStore();
    await deleteWork();
    savedWork = null;
    $('work-resume-prompt').hidden = true;
    $('work-delete').disabled = true;
    workMessage('Bu tarayıcıdaki kayıt silindi. Açık kitapların listede duruyor.');
  } catch (error) {workMessage('Kayıt silinemedi: ' + error.message, true);}
  finally {workBusy = false;}
}
function renderKindleGuide() {
  const sender = delivery.sender_email;
  $('kindle-sender').textContent = sender || 'Gönderici adresi henüz alınamadı.';
  $('kindle-copy').disabled = !sender;
}
async function installWork() {
  $('work-save').addEventListener('click', saveWorkHere);
  $('work-resume').addEventListener('click', resumeWorkHere);
  $('work-delete').addEventListener('click', eraseWorkHere);
  $('work-new').addEventListener('click', () => {
    $('work-resume-prompt').hidden = true;
    workMessage('Yeni çalışma açık. Önceki kayıt, Kaydet ile değiştirilene veya silinene kadar durur.');
  });
  $('kindle-copy').addEventListener('click', async () => {
    try {await navigator.clipboard.writeText(delivery.sender_email); status('Künye gönderici adresi kopyalandı.', false, true);}
    catch {status('Kopyalanamadı. Gönderici adresini seçip elle kopyalayabilirsin.', true);}
  });
  try {
    const {readWork} = await workStore();
    savedWork = await readWork();
    $('work-delete').disabled = !savedWork;
    if (savedWork) {
      $('work-resume-description').textContent = savedWork.items.length + ' kitap · ' + workTime(savedWork);
      $('work-resume-prompt').hidden = false;
      workMessage('Kaydedilmiş bir çalışman var. Devam edebilir veya yeni çalışma açabilirsin.');
      status('Kaydedilmiş çalışman var. Sayfanın altındaki Devam et ile açabilirsin.');
    }
  } catch (error) {
    $('work-delete').disabled = false;
    workMessage(error.message, true);
  }
  return Boolean(savedWork);
}
