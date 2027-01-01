'use strict';

const readerProfiles = {
  general: {format: 'original', hint: 'Orijinal biçimi korur.'},
  kobo: {format: 'kepub', hint: 'Kobo için KEPUB biçimini seçer.'},
  kindle: {format: 'original', hint: 'Kindle’a gönderim için standart EPUB biçimini seçer.'},
};
const readerTags = new Set([
  'p', 'div', 'span', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'pre', 'code',
  'strong', 'em', 'b', 'i', 'u', 's', 'small', 'sub', 'sup', 'br', 'hr', 'ol', 'ul', 'li',
  'dl', 'dt', 'dd', 'figure', 'figcaption', 'table', 'caption', 'thead', 'tbody', 'tfoot',
  'tr', 'td', 'th',
]);
const readerCache = new WeakMap();
const readerDialog = $('reader-preview');
const readerList = $('reader-chapter-list');
const readerScreenContent = $('reader-screen-content');
let readerSample = null;
let readerRequest = null;
let readerPageIndex = 0;
let readerPageCount = 1;
let readerLayoutFrame = 0;

function appendReaderContent(parent, values) {
  for (const value of values) {
    if (typeof value === 'string') {
      parent.append(document.createTextNode(value));
    } else if (Array.isArray(value) && readerTags.has(value[0]) && Array.isArray(value[1])) {
      const element = document.createElement(value[0]);
      appendReaderContent(element, value[1]);
      parent.append(element);
    }
  }
}

function readerProfileAvailable() {
  return $('reader-profile').value !== 'kindle' || current?.input_format !== 'kepub';
}

function updateReaderPages() {
  readerLayoutFrame = 0;
  const active = readerDialog.open && readerDialog.dataset.profile === 'kobo' &&
    Boolean(readerSample?.result.chapters.length);
  for (const id of ['reader-screen-title', 'reader-page-number', 'reader-page-actions']) {
    $(id).hidden = !active;
  }
  if (!active) {
    readerScreenContent.scrollLeft = 0;
    return;
  }
  const width = readerScreenContent.clientWidth;
  if (!width) return;
  const gap = parseFloat(getComputedStyle($('reader-page')).columnGap) || 0;
  const stride = width + gap;
  readerPageCount = Math.max(1, Math.round((readerScreenContent.scrollWidth + gap) / stride));
  readerPageIndex = Math.min(readerPageIndex, readerPageCount - 1);
  readerScreenContent.scrollLeft = readerPageIndex * stride;
  $('reader-page-number').textContent = `Sayfa ${readerPageIndex + 1} / ${readerPageCount}`;
  $('reader-previous-page').disabled = readerPageIndex === 0 && readerSample.index === 0;
  $('reader-next-page').disabled = readerPageIndex === readerPageCount - 1 &&
    readerSample.index === readerSample.result.chapters.length - 1;
}

function scheduleReaderPages() {
  if (!readerLayoutFrame) readerLayoutFrame = requestAnimationFrame(updateReaderPages);
}

function turnReaderPage(direction) {
  if (readerDialog.dataset.profile !== 'kobo' || !readerSample?.result.chapters.length) return;
  const next = readerPageIndex + direction;
  if (next >= 0 && next < readerPageCount) {
    readerPageIndex = next;
    updateReaderPages();
  } else {
    showReaderChapter(readerSample.index + direction, direction < 0);
  }
}

function updateReaderAppearance() {
  const profile = $('reader-profile').value;
  const size = $('reader-text-size').value;
  const theme = $('reader-page-theme').value;
  const page = $('reader-page');
  readerDialog.dataset.profile = profile;
  $('reader-screen').dataset.theme = theme;
  Object.assign(page.dataset, {profile, size, theme});
  scheduleReaderPages();
  const available = readerProfileAvailable();
  $('reader-use-profile').disabled = !available;
  $('reader-profile-hint').textContent = available ? readerProfiles[profile].hint :
    'Kindle’a göndermek için standart bir EPUB yükle.';
  try {
    localStorage.setItem('kunye-reader-preferences', JSON.stringify({profile, size, theme}));
  } catch { /* The preview can run without storage. */ }
}

function loadReaderPreferences() {
  try {
    const prefs = JSON.parse(localStorage.getItem('kunye-reader-preferences') || '{}');
    for (const [id, key] of [['reader-profile','profile'], ['reader-text-size','size'], ['reader-page-theme','theme']]) {
      const select = $(id);
      if (Array.from(select.options).some(option => option.value === prefs[key])) select.value = prefs[key];
    }
  } catch { /* Use the controls' defaults. */ }
}

function showReaderChapter(index, lastPage = false) {
  const chapter = readerSample?.result.chapters[index];
  if (!chapter) return;
  readerSample.index = index;
  readerPageIndex = lastPage ? Infinity : 0;
  readerList.value = String(index);
  $('reader-previous-chapter').disabled = index === 0;
  $('reader-next-chapter').disabled = index === readerSample.result.chapters.length - 1;
  const page = $('reader-page');
  page.replaceChildren();
  appendReaderContent(page, chapter.content);
  if (chapter.clipped) page.append(node('p', 'Bölümün ilk kısmı gösteriliyor.', 'reader-excerpt-note'));
  $('reader-page-scroll').scrollTop = 0;
  scheduleReaderPages();
}

function showReaderSample(sample) {
  readerSample = sample;
  const {chapters, limited, skipped} = sample.result;
  $('reader-chapters').hidden = !chapters.length;
  $('reader-page-scroll').hidden = !chapters.length;
  const details = [];
  if (limited) details.push('Kitabın ilk bölümleri gösteriliyor.');
  if (skipped) details.push(skipped + ' bölümün metni görüntülenemedi.');
  $('reader-preview-status').textContent = chapters.length ? details.join(' ') :
    'Bu kitapta görüntülenebilen bölüm metni bulunamadı.';
  if (!chapters.length) {
    scheduleReaderPages();
    return;
  }
  readerList.replaceChildren(...chapters.map((chapter, index) => {
    const option = node('option', chapter.number + '. ' + (chapter.title || 'Bölüm'));
    option.value = String(index);
    return option;
  }));
  showReaderChapter(sample.index);
}

async function openReaderPreview() {
  if (!file || busy || readerDialog.open) return;
  const source = workingFile();
  $('reader-preview-name').textContent = metadata().title || file.name;
  $('reader-screen-title').textContent = $('reader-preview-name').textContent;
  const cover = coverUsed && chosenCover().ready ? chosenCover().url : current.cover;
  $('reader-preview-cover').hidden = !cover;
  if (cover) $('reader-preview-cover').src = cover;
  else $('reader-preview-cover').removeAttribute('src');
  $('reader-chapters').hidden = true;
  $('reader-page-scroll').hidden = true;
  $('reader-preview-status').textContent = 'Kitap önizlemesi hazırlanıyor…';
  updateReaderAppearance();
  readerDialog.showModal();
  const stored = readerCache.get(source);
  if (stored) {
    showReaderSample(stored);
    return;
  }
  const controller = new AbortController();
  readerRequest = controller;
  const form = new FormData();
  form.append('file', source, file.name);
  try {
    const response = await api('/web/epub/preview', {method: 'POST', body: form, signal: controller.signal});
    const sample = {result: await response.json(), index: 0};
    if (readerRequest !== controller || !readerDialog.open) return;
    readerCache.set(source, sample);
    showReaderSample(sample);
  } catch (error) {
    if (readerRequest === controller && !controller.signal.aborted) {
      $('reader-preview-status').textContent = error.message || 'Kitap önizlemesi açılamadı.';
    }
  } finally {
    if (readerRequest === controller) readerRequest = null;
  }
}

loadReaderPreferences();
new ResizeObserver(scheduleReaderPages).observe(readerScreenContent);
$('open-reader-preview').addEventListener('click', openReaderPreview);
$('close-reader-preview').addEventListener('click', () => readerDialog.close());
readerDialog.addEventListener('close', () => {
  if (readerDialog.open) return;
  readerRequest?.abort();
  readerRequest = null;
  readerSample = null;
  readerPageIndex = 0;
  $('reader-page').replaceChildren();
  scheduleReaderPages();
});
for (const id of ['reader-profile', 'reader-text-size', 'reader-page-theme']) {
  $(id).addEventListener('change', updateReaderAppearance);
}
readerList.addEventListener('change', () => showReaderChapter(Number(readerList.value)));
$('reader-previous-chapter').addEventListener('click', () => showReaderChapter(readerSample.index - 1));
$('reader-next-chapter').addEventListener('click', () => showReaderChapter(readerSample.index + 1));
$('reader-previous-page').addEventListener('click', () => turnReaderPage(-1));
$('reader-next-page').addEventListener('click', () => turnReaderPage(1));
readerScreenContent.addEventListener('keydown', event => {
  if (readerDialog.dataset.profile !== 'kobo') return;
  if (event.key === 'ArrowLeft' || event.key === 'PageUp') {
    event.preventDefault();
    turnReaderPage(-1);
  } else if (event.key === 'ArrowRight' || event.key === 'PageDown') {
    event.preventDefault();
    turnReaderPage(1);
  }
});
$('reader-use-profile').addEventListener('click', () => {
  if (!file || busy || !readerProfileAvailable()) return;
  const profile = readerProfiles[$('reader-profile').value];
  const output = $('output-format');
  if (output.value !== profile.format) {
    output.value = profile.format;
    output.dispatchEvent(new Event('change'));
  }
  readerDialog.close();
  status(profile.hint, false, true);
});
