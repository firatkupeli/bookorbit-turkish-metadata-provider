'use strict';
const $ = id => document.getElementById(id);
let rawDate='',delivery={reader:false,mail:false,mail_codes:false,mail_preview:false,loaded:false};
const fields = ['title','authors','translators','publisher','series_name','series_index','isbn','published_date','language','tags','description'];
const labels = {title:'Kitap adı',authors:'Yazarlar',translators:'Çevirmenler',publisher:'Yayınevi',series_name:'Seri adı',series_index:'Seri no',isbn:'ISBN',published_date:'Yayın tarihi',language:'Dil',tags:'Etiketler / Konular',description:'Açıklama'};
const sourceNames = {kitapyurdu:'Kitapyurdu',kitapsec:'Kitapseç',openlibrary:'Open Library',auto:'Otomatik',all:'Tüm kaynaklar'};
const editionFields = ['isbn','publisher','published_date','translators','language','series_name','series_index'];
let mailMode='email';
let mailRequest=null;
let codeJob=null,codeRequest=null,codeTimer=null,resendUntil=0;
let file=null, current=null, selected=null, busy=false, prepared=null, differenceOnly=false;
let coverUrl=null, coverId=null, coverHash=null, coverInfo=null, coverLoading=false, loadNumber=0;
let coverBlob=null, restoredSourceCover=false;
let manualCover=null, manualUrl=null, manualInfo=null, manualHash=null, coverCandidate='source', coverUsed=false;
const choices=Object.fromEntries(fields.map(id=>[id,{use:false,manual:false,offered:false}]));
const errors={unauthorized:'Erişim anahtarı gerekli veya yanlış. Bağlantı ayarını kontrol et.',provider_busy:'Başka bir arama sürüyor. Biraz sonra tekrar dene.',editor_busy:'Başka bir kitap işleniyor. Biraz sonra tekrar dene.',provider_rate_limited:'İstek sınırına ulaşıldı. Biraz sonra tekrar dene.',source_rate_limited:'Kaynak istekleri geçici olarak sınırladı.',invalid_isbn:'ISBN kontrol basamağı geçersiz.',upload_too_large:'EPUB veya KEPUB dosyası en fazla 50 MiB olabilir.',source_robots_disallowed:'Kaynak otomatik erişime izin vermiyor.',source_robots_unavailable:'Kaynağın erişim kuralları şu anda doğrulanamıyor.',source_access_refused:'Kaynak erişimi reddetti. Diğer kaynağı veya elle düzenlemeyi kullanabilirsin.',source_network_error:'Kaynağa bağlanılamadı.',source_timeout:'Kaynak yanıtı zaman aşımına uğradı.',search_deadline_exceeded:'Arama zaman aşımına uğradı. Biraz sonra tekrar dene.',source_search_markup_changed:'Kaynağın arama yapısı okunamadı. Diğer kaynağı deneyebilirsin.',source_book_markup_changed:'Kaynak kitap bilgisi okunamadı.',book_not_found:'Kitap kaydı bulunamadı.',query_author_or_isbn_required:'ISBN, kitap adı veya yazar gir.',same_origin_required:'Bu işlemi Künye’nin kendi sayfasından yap.'};

Object.assign(errors,{"reader_storage_full":"Geçici dosya alanı dolu. Biraz sonra yeniden dene.","reader_expired": "Kod bulunamadı veya süresi doldu. Kobo’da yeni kod oluştur.", "reader_has_book": "Bu oturumda bir kitap zaten hazır. Kobo’da Yeni kod oluştur düğmesini kullan.", "reader_capacity": "Geçici aktarım alanı dolu. Biraz sonra yeniden dene.", "reader_disabled": "Kobo aktarımı sunucuda kapalı.", "delivery_rate_limited": "Gönderim sınırına ulaşıldı. Biraz sonra yeniden dene.", "mail_not_configured": "E-posta ayarları eksik veya gönderim kapalı.", "mail_unauthorized": "Gönderim anahtarı yanlış. Gmail şifreni bu alana yazma.", "mail_recipient_not_allowed": "Bu alıcı sunucunun izin verdiği adresler arasında değil.", "mail_busy": "Başka bir e-posta gönderiliyor. Biraz sonra yeniden dene.", "mail_auth_failed": "Gmail kimlik doğrulaması başarısız. Sunucu sahibi uygulama şifresini kontrol etmeli.", "mail_recipient_refused": "Posta sunucusu alıcıyı kabul etmedi.", "mail_delivery_unknown": "Gönderim sonucu doğrulanamadı. Tekrar göndermeden önce gelen kutunu kontrol et."});

Object.assign(errors,{"mail_code_disabled": "Kodla gönderim bu sunucuda kapalı veya posta ayarları eksik.", "mail_code_expired": "Kodun süresi doldu. Bu dosya için yeni kod al.", "mail_code_invalid": "Kod hatalı. E-postandaki 6 haneli kodu kontrol et.", "mail_code_attempts": "Yanlış deneme sınırına ulaşıldı. Yeni kod al.", "mail_code_used": "Bu kod zaten kullanıldı. Başka kitap için yeni kod al.", "mail_code_binding_changed": "Adres veya gönderim bilgisi değişti. Yeni kod al.", "mail_code_file_changed": "Kitabın dosyası değişti. Bu dosya için yeni kod al.", "mail_code_unavailable": "Bu kod kullanılamıyor. Yeni kod al.", "mail_code_capacity": "Kod oturumları dolu. Biraz sonra yeniden dene."});
Object.assign(errors,{
  epubcheck_unavailable:'EPUBCheck bu kurulumda hazır değil. Künye’nin hızlı kontrolünü kullanabilirsin.',
  epubcheck_timeout:'EPUBCheck zaman sınırına ulaştı.',
  epubcheck_failed:'EPUBCheck raporu tamamlanamadı.'
});

function node(tag,text,className){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(className)el.className=className;return el;}
let noticeTimer;
function closeNotice(){
  clearTimeout(noticeTimer);
  $('notice').hidden=true;
}
function status(text,error=false,notify=error){
  $('status').textContent=text;
  $('status').classList.toggle('error',error);
  closeNotice();
  if(!notify)return;
  $('notice-text').textContent=text;
  $('notice').classList.toggle('error',error);
  $('notice').hidden=false;
  if(!error)noticeTimer=setTimeout(closeNotice,6000);
}
function arrayField(id){return id==='authors'||id==='translators'||id==='tags';}
function inputValue(id){if(id==='published_date'&&!choices[id].manual)return rawDate;return arrayField(id)?$(id).value.split('\n').map(v=>v.trim()).filter(Boolean):$(id).value.trim();}
function original(id){return current?.metadata[id]??(arrayField(id)?[]:'');}
function same(a,b){return JSON.stringify(a??'')===JSON.stringify(b??'');}
function nonempty(value){return Array.isArray(value)?value.length>0:Boolean(value?.trim());}
function display(value){return (Array.isArray(value)?value.join('\n'):value)||'—';}
function setInput(id,value){if(id==='published_date'){rawDate=value||'';$(id).value=KunyeDates.short(rawDate);return;}$(id).value=Array.isArray(value)?value.join('\n'):(value||'');}
function metadata(){return Object.fromEntries(fields.map(id=>[id,choices[id].use?inputValue(id):original(id)]));}
function imageLabel(info){return info?`${info.width} × ${info.height} px · ${info.format==='JPEG'?'JPG':info.format} · ${info.bytes>=1000000?(info.bytes/1000000).toFixed(2)+' MB':Math.max(1,Math.round(info.bytes/1000))+' KB'}`:'Ölçü bilgisi yok';}
function chosenCover(){return coverCandidate==='manual'?{url:manualUrl,info:manualInfo,hash:manualHash,ready:Boolean(manualCover)}:{url:coverUrl,info:coverInfo,hash:coverHash,ready:Boolean(coverId)};}
function coverChanged(){return coverUsed&&chosenCover().ready&&(!current?.cover_sha256||current.cover_sha256!==chosenCover().hash);}
function exportOptions(){return {metadata:metadata(),preserve_published_date:!choices.published_date.use,preserve_tags:!choices.tags.use,cover_provider_id:coverUsed&&coverCandidate==='source'&&!restoredSourceCover?coverId:null,expected_cover_sha256:coverUsed?chosenCover().hash:null,upgrade_epub3:$('upgrade-epub3').checked};}
function workingFile(){return activeEntry?.repairFile||file;}
function fingerprint(){return JSON.stringify({book:activeEntry?.id,repaired:Boolean(activeEntry?.repairFile),options:exportOptions(),format:$('output-format').value});}
function invalidate(){if(activeEntry){activeEntry.stage='review';activeEntry.message='Düzenlendi · Hazırla';activeEntry.skipped=false;}prepared=null;mailRequest=null;clearCodeJob('Kitap veya seçimler değişti. Bu dosya için yeni kod al.');$('output-report').hidden=true;renderState();}

async function api(path,options={}){
  const headers=new Headers(options.headers||{});headers.set('X-BookOrbit-Web','1');
  const token=$('token').value.trim().replace(/^Bearer\s+/i,'');if(token)headers.set('Authorization','Bearer '+token);
  const response=await fetch(path,{...options,headers,credentials:'omit',cache:'no-store'});
  if(!response.ok){let body={};try{body=await response.json();}catch{}const delay=response.headers.get('retry-after');const error=new Error((body.message||errors[body.error]||'İşlem tamamlanamadı. Dosyayı ve kaynak erişimini kontrol et.')+(delay?` (${delay} saniye sonra yeniden deneyebilirsin.)`:''));error.code=body.error;error.retryAfter=Number(delay||0);throw error;}
  return response;
}
async function loadUpdateStatus(){
  const indicator=$('update-status'),link=$('update-link');
  try{
    const data=await(await api('/web/update-status')).json();
    if(data.state==='available'&&data.url?.startsWith('https://github.com/firatkupeli/bookorbit-turkish-metadata-provider/releases/tag/')){
      indicator.textContent='Yeni sürüm var · '+data.version;
      indicator.dataset.state='available';
      link.href=data.url;
      link.hidden=false;
    }else{
      const messages={current:'Güncelsin',preview:'Önizleme sürümü',pending:'Yayın hazırlanıyor'};
      indicator.textContent=messages[data.state]||'Güncelleme kontrol edilemedi';
    }
  }catch{
    indicator.textContent='Güncelleme kontrol edilemedi';
  }
}
async function action(message,work){
  if(busy)return;busy=true;$('workspace').inert=true;$('action-bar').inert=true;renderState();status(message);
  try{await work();}catch(error){status(error.message||'İşlem tamamlanamadı.',true);}
  finally{busy=false;$('workspace').inert=false;$('action-bar').inert=false;renderState();}
}

function cleanTags(values){
  const seen=new Set();
  return values.map(value=>value.normalize('NFC').trim().replace(/\s+/g,' ')).filter(value=>{
    const key=value.toLowerCase();if(!value||seen.has(key))return false;seen.add(key);return true;
  });
}
function editTags(values){
  $('tags').value=cleanTags(values).join('\n');choices.tags.manual=true;choices.tags.use=true;
  $('tag-entry').focus();invalidate();
}
function addTag(){
  if(!file||busy)return;
  const value=$('tag-entry').value.trim();
  if(!value)return;
  const values=cleanTags([...inputValue('tags'),value]);
  if(values.length>200||values.some(tag=>tag.length>300)){status('En fazla 200 etiket; her etiket en fazla 300 karakter olmalı.',true);return;}
  $('tag-entry').value='';editTags(values);
}
function renderTags(){
  const container=$('tag-chips'),signature=$('tags').value;
  if(container.dataset.value===signature)return;
  container.dataset.value=signature;container.replaceChildren();
  for(const [index,value] of inputValue('tags').entries()){
    const chip=node('span',undefined,'tag-chip'),remove=node('button','×');remove.type='button';
    remove.setAttribute('aria-label','Etiketi kaldır: '+value);
    remove.addEventListener('click',()=>{if(file&&!busy)editTags(inputValue('tags').filter((_,i)=>i!==index));});
    chip.append(node('span',value),remove);container.append(chip);
  }
}

function buildRows(){
  for(const id of fields){
    const row=node('article',undefined,'field-row');row.id='row-'+id;row.dataset.field=id;
    const heading=node('div',undefined,'row-heading'),name=node('div');name.append(node('h3',labels[id]));
    const badge=node('span','Korunuyor','field-state');badge.id='state-'+id;name.append(badge);
    const buttons=node('div',undefined,'choice-buttons');
    for(const [key,text] of [['keep','Koru'],['use','Kullan']]){const button=node('button',text);button.type='button';button.id=key+'-'+id;button.setAttribute('aria-label',labels[id]+': '+text);button.setAttribute('aria-pressed',String(key==='keep'));button.addEventListener('click',()=>{if(!file||busy)return;choices[id].use=key==='use';invalidate();});buttons.append(button);}
    heading.append(name,buttons);
    const grid=node('div',undefined,'field-grid'),before=node('p','—','current-value');before.id='before-'+id;
    const proposed=node('div',undefined,'proposed-value'),input=node(['authors','translators','description'].includes(id)?'textarea':'input');input.id=id;input.setAttribute('aria-label',labels[id]+' · Yeni bilgi');
    input.maxLength=id==='description'?50000:id==='title'||id==='publisher'?1000:id==='isbn'||id==='published_date'?64:id==='language'?50:id==='series_name'?1000:id==='series_index'?64:15050;
    if(input.tagName==='TEXTAREA')input.rows=id==='description'?6:2;else input.type='text';
    input.placeholder=arrayField(id)?'Her satıra bir kişi':id==='published_date'?'GG.AA.YYYY veya YYYY-MM-DD':id==='language'?'tr veya tr-TR':id==='series_name'?'Örn. Amber Yıllıkları':id==='series_index'?'Örn. 1 veya 1.5':'Elle düzenleyebilirsin';
    input.addEventListener('input',()=>{choices[id].manual=true;choices[id].use=true;invalidate();});
    const note=node('p','Bir baskı seç veya bilgiyi elle düzenle.','field-note');note.id='note-'+id;proposed.append(input,note);
    if(id==='tags'){
      input.type='hidden';
      const chips=node('div',undefined,'tag-chips');chips.id='tag-chips';chips.setAttribute('aria-label','Düzenlenen etiketler');
      const entry=node('input');entry.id='tag-entry';entry.type='text';entry.maxLength=300;entry.placeholder='Örn. Roman · Enter ile ekle';entry.setAttribute('aria-label','Yeni etiket');
      entry.addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();addTag();}});
      const add=node('button','Etiket ekle','secondary');add.type='button';add.addEventListener('click',addTag);
      const controls=node('div',undefined,'tag-controls');controls.append(entry,add);
      proposed.prepend(chips,controls);
    }
    row.addEventListener('focusout',()=>queueMicrotask(()=>{if(!row.contains(document.activeElement))renderState();}));
    if(id==='published_date'){
      input.setAttribute('aria-describedby','date-example date-error');
      const example=node('p','Örn. 27.02.2025 veya 2025-02-27 · Yalnız yıl da yazabilirsin.','date-example');example.id='date-example';
      const pickerLabel=node('label','Takvimden seç','calendar-label'),picker=node('input');picker.type='date';picker.id='date-calendar';picker.min='0001-01-01';picker.max='9999-12-31';pickerLabel.htmlFor=picker.id;
      picker.addEventListener('change',()=>{if(!picker.value)return;input.value=picker.value;choices[id].manual=true;choices[id].use=true;invalidate();});
      const error=node('p','','date-error');error.id='date-error';error.setAttribute('role','status');
      const detail=node('details',undefined,'date-details'),summary=node('summary','Özgün tarih / saat ayrıntısı'),raw=node('code');raw.id='date-raw';detail.append(summary,raw);
      proposed.append(example,pickerLabel,picker,error,detail);
    }
    grid.append(before,proposed);row.append(heading,grid);$('comparison-fields').append(row);
  }
}

function renderState(){
  let differences=0,changes=0,visible=0;
  for(const id of fields){
    const choice=choices[id],different=Boolean(file)&&!same(original(id),inputValue(id)),changed=Boolean(file)&&choice.use&&different;
    if(different)differences++;if(changed)changes++;
    const row=$('row-'+id);row.classList.toggle('used',changed);row.classList.toggle('different',different);row.hidden=differenceOnly&&!different&&!row.contains?.(document.activeElement);if(!row.hidden)visible++;
    $('before-'+id).textContent=display(id==='published_date'?KunyeDates.short(original(id)):original(id));$('state-'+id).textContent=!file?'Bekliyor':changed?'Kullanılacak':choice.use?'Aynı bilgi':different?'Farklı':'Korunuyor';
    $('keep-'+id).setAttribute('aria-pressed',String(!choice.use));$('use-'+id).setAttribute('aria-pressed',String(choice.use));
    $('use-'+id).disabled=!file||(!choice.offered&&!choice.manual);
    $('note-'+id).textContent=choice.manual?'Elle düzenlendi · '+(choice.use?'Kullan seçili.':'Koru seçili.'):choice.offered?(id==='tags'?'Kaynak etiketleri · Ekleyip çıkarabilirsin.':arrayField(id)?'Her satıra bir kişi · İstersen düzenleyebilirsin.':'Kaynak önerisi · İstersen düzenleyebilirsin.'):selected?'Kaynakta bu alan yok. Elle düzenleyebilirsin.':'Bir baskı seç veya bilgiyi elle düzenle.';
    if(id==='published_date'){
      $('date-raw').textContent=original(id)||'Özgün tarih yok.';
      const dateError=choice.use?KunyeDates.error(inputValue(id)):'';
      $('date-error').textContent=dateError;$(id).setAttribute('aria-invalid',String(Boolean(dateError)));
      if(document.activeElement!==$('date-calendar'))$('date-calendar').value=KunyeDates.calendar(inputValue(id));
      $('note-'+id).textContent+=' Koru, özgün tarih ve saat dilimini aynen saklar.';
    }
  }
  renderTags();
  $('difference-count').textContent=String(differences);$('no-differences').hidden=!differenceOnly||visible>0;
  $('show-differences').setAttribute('aria-pressed',String(differenceOnly));$('show-all').setAttribute('aria-pressed',String(!differenceOnly));
  $('search').disabled=!file||busy;$('restore-original').disabled=!file||busy;$('check-book').disabled=!file||busy;
  $('fill-empty').disabled=!selected||busy;$('use-all').disabled=!selected||busy||coverLoading;
  const invalidDate=choices.published_date.use&&Boolean(KunyeDates.error(inputValue('published_date')));
  $('download').disabled=!file||busy||invalidDate;
  $('send-reader').disabled=!file||busy||invalidDate||!delivery.reader||!delivery.loaded;
  $('reader-ready').textContent=!file?'Önce bir EPUB veya KEPUB yükle.':busy?'Kitap hazırlanıyor…':invalidDate?'Yayın tarihindeki hatayı düzelt veya Koru seç.':!delivery.loaded?'Gönderim ayarları henüz alınamadı.':!delivery.reader?'Kobo aktarımı bu sunucuda kapalı.':'Göndermeye hazır · Kobo ekranındaki kodu yaz.';
  refreshCodeControls();
  $('send-mail').disabled=!file||busy||invalidDate||!delivery.mail;
  const cover=chosenCover();$('cover-use').disabled=!file||!cover.ready||busy;$('cover-keep').setAttribute('aria-pressed',String(!coverUsed));$('cover-use').setAttribute('aria-pressed',String(coverUsed));
  $('cover-state').textContent=coverChanged()?'Kullanılacak':coverUsed?'Aynı kapak':'Korunuyor';document.querySelector('.cover-row').classList.toggle('used',coverChanged());
  $('found-cover').hidden=coverCandidate!=='source'||!coverUrl;$('manual-cover-image').hidden=coverCandidate!=='manual'||!manualUrl;
  $('no-proposed-cover').hidden=Boolean(cover.url);$('no-proposed-cover').textContent=coverLoading?'Kaynak kapağı yükleniyor…':selected?'Kaynak kapağı yok veya alınamadı.':'Bir baskı seç veya kapak yükle';
  $('proposed-cover-info').textContent=cover.info?(coverCandidate==='manual'?'Yüklediğin kapak':'Kaynak kapağı')+' · '+imageLabel(cover.info):'JPG / PNG · En fazla 5 MiB';
  $('source-candidate').disabled=!coverId;$('manual-candidate').disabled=!manualCover;$('source-candidate').checked=coverCandidate==='source';$('manual-candidate').checked=coverCandidate==='manual';
  $('remove-manual-cover').hidden=!manualCover;
  $('cover-help').textContent=coverUsed?'Seçilen kapak yeni dosyada kullanılacak.':'Mevcut kapak korunacak.';
  const formatChange=Boolean(file)&&(($('output-format').value==='kepub'&&current.input_format!=='kepub')||$('upgrade-epub3').checked);
  $('change-count').textContent=!file?'Önce bir kitap seç':changes||coverChanged()||formatChange?[changes?changes+' alan seçildi':null,coverChanged()?'Kapak seçildi':null,formatChange?'Biçim değişecek':null].filter(Boolean).join(' · '):'Bilgiler ve kapak korunuyor';
  $('change-detail').textContent='Orijinal dosyan korunur. Yeni dosya indirilir.';
  const kepub=$('output-format').value==='kepub'||current?.input_format==='kepub';$('download').replaceChildren(node('span',busy?'Hazırlanıyor…':'Uygula ve '+(kepub?'KEPUB':'EPUB')+' indir'),node('span','↓'));
  $('output-format').disabled=!file||busy;
  $('upgrade-epub3').disabled=!file||busy||Boolean(current?.epub_version.startsWith('3.'));
  renderQueue();
  renderRepairState();
}

function clearManualCover(){manualCover=null;manualInfo=null;manualHash=null;if(manualUrl)URL.revokeObjectURL(manualUrl);manualUrl=null;$('manual-cover-image').removeAttribute('src');}
function clearSourceCover(){loadNumber++;coverLoading=false;coverId=null;coverInfo=null;coverHash=null;coverBlob=null;restoredSourceCover=false;if(coverUrl)URL.revokeObjectURL(coverUrl);coverUrl=null;$('found-cover').removeAttribute('src');if(coverCandidate==='source')coverUsed=false;}
function resetSourceFields(){for(const id of fields){if(choices[id].manual)continue;choices[id].use=false;choices[id].offered=false;setInput(id,original(id));}}
function clearSelection(){selected=null;clearSourceCover();resetSourceFields();$('match-link').hidden=true;$('proposed-heading').textContent='YENİ BİLGİ · ELLE DÜZENLEYEBİLİRSİN';$('match-details').textContent=file?'Baskı seçebilir veya bilgileri elle düzenleyebilirsin.':'Kitabını yükledikten sonra elle düzenleyebilir veya bir baskı seçebilirsin.';}

async function loadFile(candidate){
  return addBooks(candidate ? [candidate] : []);
}

function bindDrop(zone,input,handler,multiple=false){
  $(input).addEventListener('change',()=>{handler(multiple?Array.from($(input).files):$(input).files[0]);$(input).value='';});
  $(zone).addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();$(input).click();}});
  for(const type of ['dragenter','dragover'])$(zone).addEventListener(type,event=>{event.preventDefault();$(zone).classList.add('dragover');});
  for(const type of ['dragleave','drop'])$(zone).addEventListener(type,event=>{event.preventDefault();$(zone).classList.remove('dragover');});
  $(zone).addEventListener('drop',event=>handler(multiple?Array.from(event.dataTransfer.files):event.dataTransfer.files[0]));
}

function renderMatch(){
  if(!selected){
    $('proposed-heading').textContent='YENİ BİLGİ · ELLE DÜZENLEYEBİLİRSİN';
    $('match-details').textContent=file?'Baskı seçebilir veya bilgileri elle düzenleyebilirsin.':'Kitabını yükledikten sonra elle düzenleyebilir veya bir baskı seçebilirsin.';
    $('match-link').hidden=true;
    return;
  }
  const source=selected.providerId.split(':')[0];
  $('proposed-heading').textContent=(sourceNames[source]||'KAYNAK').toLocaleUpperCase('tr')+' · ELLE DÜZENLEYEBİLİRSİN';
  $('match-details').textContent=[selected.title,(selected.authors||[]).join(', '),selected.publisher,selected.pages?selected.pages+' sayfa':null].filter(Boolean).join(' · ');
  if(selected.alternativeEdition)$('match-details').textContent+=' · Olası başka baskı. Kitabındaki ISBN: '+(original('isbn')||'yok')+' · Kaynak ISBN: '+(selected.isbn13||selected.isbn10||'yok')+'. ISBN ve baskıya bağlı alanlar korunur; değiştirmek için ilgili satırda Kullan seç.';
  const url=new URL(selected.url);
  $('match-link').href=url.protocol==='https:'&&['www.kitapyurdu.com','www.kitapsec.com','openlibrary.org'].includes(url.hostname)?url.href:'#';
  $('match-link').textContent=(sourceNames[source]||'Kaynak')+' ↗';
  $('match-link').hidden=false;
}

async function selectBook(book,button,options={}){
  if((busy&&!options.batch)||!file)return;
  if(!options.preserveCover)clearSourceCover();
  selected=book;
  differenceOnly=true;
  resetSourceFields();
  const sequence=loadNumber;
  renderMatch();
  document.querySelectorAll('.result').forEach(el=>el.classList.toggle('selected',el.dataset.providerId===book.providerId));
  const proposal={title:book.title,authors:book.authors,translators:book.translators,publisher:book.publisher,series_name:book.series?.[0]?.series,series_index:book.series?.[0]?.sequence,isbn:book.isbn13||book.isbn10,published_date:book.publishedDate||book.publishedYear,language:book.languageCode,tags:book.genres||book.tags,description:book.description};
  for(const id of fields){
    choices[id].offered=nonempty(proposal[id]);
    if(!choices[id].manual)setInput(id,choices[id].offered?proposal[id]:original(id));
  }
  coverLoading=Boolean(options.loadCover!==false&&book.cover&&current.can_replace_cover!==false);
  invalidate();
  if(!options.batch)status('Baskı seçildi. İstediğin alanlarda Kullan, diğerlerinde Koru seç.');
  if(!coverLoading)return;
  try{
    const response=await api('/web/cover/'+encodeURIComponent(book.providerId)),blob=await response.blob();
    if(sequence!==loadNumber)return;
    coverUrl=URL.createObjectURL(blob);
    coverBlob=blob;
    coverId=book.providerId;
    coverHash=response.headers.get('x-cover-sha256');
    coverInfo={width:Number(response.headers.get('x-image-width')),height:Number(response.headers.get('x-image-height')),bytes:Number(response.headers.get('x-image-bytes')),format:response.headers.get('x-image-format')};
    $('found-cover').src=coverUrl;
    if(!manualCover)coverCandidate='source';
  }catch{
    if(sequence===loadNumber&&!options.batch)status('Bilgiler hazır. Kaynak kapağı alınamadı; kapak yükleyebilir veya mevcut kapağı koruyabilirsin.');
  }finally{
    if(sequence===loadNumber){coverLoading=false;renderState();}
  }
}

async function requestSearch(source=$('source-select').value){
  const params=new URLSearchParams({
    source,query:$('search-title').value.trim(),author:$('search-author').value.trim(),
    isbn:$('search-isbn').value.trim(),limit:'5'
  });
  const response=await api('/web/search?'+params);
  const data=await response.json();
  const alternatives=new Set((response.headers.get('X-Alternative-Editions')||'').split(',').filter(Boolean));
  // Compare against the uploaded edition even when the search ISBN was edited.
  const uploadedIsbn=isbnStem(original('isbn'));
  const matches=data.matches.map(book=>{
    if(book.providerId.startsWith('openlibrary:')&&uploadedIsbn&&
       isbnStem(book.isbn13||book.isbn10)!==uploadedIsbn) alternatives.add(book.providerId);
    return {...book,alternativeEdition:alternatives.has(book.providerId)};
  });
  return {...data,
    matches,
    alternatives:[...alternatives],mode:response.headers.get('X-Search-Mode')||'text',requestedIsbn:response.headers.get('X-Requested-Isbn')||'',
    exact:(response.headers.get('X-Isbn-Matches')||'').split(',').filter(id=>id&&!alternatives.has(id)),
    trail:(response.headers.get('X-Searched-Sources')||source).split(',').map(key=>sourceNames[key]).join(' → ')
  };
}

function isbnStem(value){
  const isbn=String(value||'').replace(/[\s-]/g,'').toUpperCase();
  if(/^\d{9}[\dX]$/.test(isbn))return '978'+isbn.slice(0,9);
  return /^(?:978|979)\d{10}$/.test(isbn)?isbn.slice(0,12):'';
}

function renderSearchResults(data){
  $('results').replaceChildren();
  $('result-count').textContent=String(data?.matches.length||0);
  $('continue-manual').hidden=!data||Boolean(data.matches.length);
  if(!data){
    $('results').append(node('p','Arama sonuçları burada görünecek.','empty-results'));
    return;
  }
  for(const book of data.matches){
    const button=node('button',undefined,'result');
    button.type='button';
    button.dataset.providerId=book.providerId;
    button.classList.toggle('selected',selected?.providerId===book.providerId);
    const details=[sourceNames[book.providerId.split(':')[0]],book.isbn13||book.isbn10];
    if(data.exact.includes(book.providerId))details.push('ISBN eşleşti');
    else if(book.alternativeEdition)details.push((book.isbn13||book.isbn10?'ISBN farklı':'Kaynakta ISBN yok')+' · Olası başka baskı');
    if(book.alternativeEdition)details.push(book.publishedDate||book.publishedYear,book.languageCode,(book.translators||[]).join(', '));
    button.append(
      node('strong',book.title),
      node('span',[(book.authors||[]).join(', '),book.publisher,book.pages&&book.pages+' sayfa'].filter(Boolean).join(' · ')),
      node('span',details.filter(Boolean).join(' · '),'result-source')
    );
    button.addEventListener('click',()=>selectBook(book,button));
    $('results').append(button);
  }
  if(!data.matches.length)$('results').append(node('p',data.trail+' · Sonuç alınamadı. Elle düzenleyebilirsin.','empty-results'));
}

async function search(event){
  event.preventDefault();
  await action('Baskılar aranıyor…',async()=>{
    if(!file)throw new Error('Önce bir EPUB veya KEPUB seç.');
    const button=$('search');
    button.setAttribute('aria-busy','true');
    try{
      searchResults=await requestSearch();
      renderSearchResults(searchResults);
    }catch(error){
      $('continue-manual').hidden=false;
      throw error;
    }finally{
      button.removeAttribute('aria-busy');
    }
    if(!searchResults.matches.length){
      status('Eşleşen baskı bulunamadı. Kitabını elle düzenleyebilirsin.',true);
      return;
    }
    status(searchResults.trail+' · '+searchResults.matches.length+' baskı bulundu. '+(searchResults.alternatives?.length?'Tam ISBN yerine başlık ve yazarla olası başka baskılar bulundu; ISBN ve kapak varsayılan olarak korunur.':'Karşılaştırmak için birini seç.'),false,true);
  });
}

function applyBulk(onlyEmpty){
  if(!selected||busy)return;
  for(const id of fields){if(selected.alternativeEdition&&editionFields.includes(id)&&!choices[id].manual)continue;if((choices[id].offered||choices[id].manual)&&(!onlyEmpty||!nonempty(original(id))))choices[id].use=true;}
  invalidate();status(selected.alternativeEdition?'Kaynak önerileri seçildi. ISBN ve baskıya bağlı alanlar korunuyor; değiştirmek istediğin satırda Kullan seç.':onlyEmpty?'Boş alanlar için kaynak önerileri seçildi.':'Kaynakta bulunan alanlar seçildi. Kapak tercihini Koru/Kullan ile belirleyebilirsin.');
}
async function loadManualCover(candidate){
  if(!candidate||busy)return;if(!file){status('Önce bir EPUB veya KEPUB seç.',true);return;}
  if(!/\.(jpe?g|png)$/i.test(candidate.name)||candidate.size>5*1024*1024){status('En fazla 5 MiB boyutunda JPG veya PNG kapak seç.',true);return;}
  await action('Kapak ve ölçüleri kontrol ediliyor…',async()=>{
    const form=new FormData();form.append('cover',candidate);const data=await(await api('/web/cover/inspect',{method:'POST',body:form})).json();
    clearManualCover();manualCover=candidate;manualInfo=data.info;manualHash=data.sha256;manualUrl=URL.createObjectURL(candidate);$('manual-cover-image').src=manualUrl;coverCandidate='manual';coverUsed=true;invalidate();status('Yüklediğin kapak seçildi. Ölçüleri karşılaştırabilir veya Koru ile mevcut kapağa dönebilirsin.');
  });
}
function updateFormat(){
  $('format-help').textContent=$('output-format').value==='kepub'?'Kobo KEPUB bu tarayıcıda hazırlanır. Mevcut KEPUB yeniden dönüştürülmez.':'EPUB veya mevcut KEPUB yapısı korunur.';
  $('upgrade-help').textContent=current?.epub_version.startsWith('3.')?'Bu kitap zaten EPUB 3.':$('upgrade-epub3').checked?'İçindekiler EPUB 3’e aktarılır; dosya indirilmeden kontrol edilir.':'İsteğe bağlı · Bölüm sırası ve kitap içeriği korunur.';renderState();
}
const reportGroups={archive:'Arşiv',structure:'Kitap yapısı',metadata:'Metaveri',navigation:'İçindekiler',links:'Bağlantılar',resources:'Görseller ve kaynaklar'};
const severityLabels={fatal:'Kritik hata',error:'Hata',warning:'Uyarı',usage:'Kullanım',info:'Bilgi'};
function reportIssues(issues,label,open,grouped=false){
  const details=node('details'),summary=node('summary',label);
  details.open=open;
  details.append(summary);
  const groups=new Map();
  for(const issue of issues){
    const key=grouped?issue.group:'';
    if(!groups.has(key))groups.set(key,[]);
    groups.get(key).push(issue);
  }
  for(const [group,items] of groups){
    if(group)details.append(node('h5',reportGroups[group]||group));
    const list=node('ul',undefined,'report-issues');
    for(const issue of items){
      const item=node('li');
      item.append(node('span',[severityLabels[issue.severity],grouped?'':issue.code,issue.message].filter(Boolean).join(' · ')));
      if(issue.file){
        const location=issue.line&&issue.code!=='invalid_xml'?' · Satır '+issue.line+(issue.column?', sütun '+issue.column:''):'';
        item.append(node('small',issue.file+location,'issue-file'));
      }
      list.append(item);
    }
    details.append(list);
  }
  return details;
}
function renderReport(target,report){
  target.replaceChildren();target.append(node('p',report.errors?`${report.errors} hata · ${report.warnings} uyarı`:report.warnings?`${report.warnings} uyarı`:'Denetlenen alanlarda sorun bulunmadı','report-badge '+(report.errors?'has-errors':report.warnings?'has-warnings':'is-clear')));
  const quality=report.quality;
  if(quality){
    const scored=Number.isInteger(quality.score);
    const score=node('div',undefined,'quality-score');
    score.append(
      node('strong',scored?'Teknik puan '+quality.score+'/100':'Teknik puan · Denetim kısmi'),
      node('span',scored?'Hatalar −'+quality.error_deduction+' · Uyarılar −'+quality.warning_deduction:
        'Kısmi denetimde puan hesaplanmaz.','hint')
    );
    target.append(score);
  }
  const stats=report.stats;target.append(node('p',`${stats.files} dosya · ${stats.reading_order} okuma öğesi · ${stats.images} görsel · ${stats.checked_documents} belge denetlendi`,'report-stats'));
  if(report.issues.length)target.append(reportIssues(report.issues,'Bulguları göster',report.errors>0,true));
  if(report.issues_truncated)target.append(node('p','İlk 100 bulgu gösteriliyor.','hint'));target.append(node('p',report.scope,'report-scope'));
}

function downloadBlob(blob,name){
  const url=URL.createObjectURL(blob),link=node('a');
  link.href=url;
  link.download=name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function downloadPrepared(){
  if(!prepared||prepared.fingerprint!==fingerprint())throw new Error('Seçimler değişti. Dosyayı yeniden hazırla.');
  downloadBlob(prepared.blob,prepared.name);
}
function showPreparedReport(){
  renderReport($('output-report'),prepared.data.report);
  $('output-report').prepend(node('h3','Hazırlanan dosyanın kontrolü'));
  $('output-report').hidden=false;
  renderEpubCheck($('epubcheck-output'),prepared.epubcheck,'Hazırlanan dosya');
}
async function prepareBook(outputFormat){
  if(!file)throw new Error('Önce bir EPUB veya KEPUB seç.');
  if(!metadata().title.trim())throw new Error('Kitap adı boş bırakılamaz.');
  const dateError=choices.published_date.use?KunyeDates.error(inputValue('published_date')):'';
  if(dateError){$('published_date').focus();throw new Error(dateError);}
  const signature=fingerprint()+'|'+outputFormat;
  if(prepared?.signature!==signature){
    const form=new FormData();form.append('file',workingFile(),file.name);form.append('options',JSON.stringify(exportOptions()));if(coverUsed&&coverCandidate==='manual'&&manualCover)form.append('cover',manualCover);else if(coverUsed&&coverCandidate==='source'&&restoredSourceCover&&coverBlob)form.append('cover',coverBlob,'kaydedilmis-kapak.png');
    const response=await api('/web/epub/export',{method:'POST',body:form});let blob=await response.blob();
    const match=(response.headers.get('content-disposition')||'').match(/filename\*=UTF-8''([^;]+)/i);let name=match?decodeURIComponent(match[1]):'kitap-kunye.epub';
    if(outputFormat==='kepub'){
      const {convertToKepub}=await import('/assets/kepub.js?v='+document.body.dataset.assetTag);blob=await convertToKepub(blob,percent=>status(`Kobo KEPUB hazırlanıyor… %${percent}`));name=name.replace(/(?:\.kepub)?\.epub$/i,'.kepub.epub');
    }
    status('Hazırlanan dosya kontrol ediliyor…');const check=new FormData();check.append('file',blob,name);const data=await(await api('/web/epub/check',{method:'POST',body:check})).json();prepared={blob,name,data,fingerprint:fingerprint(),signature};
  }
  showPreparedReport();
  return prepared;
}
async function exportBook(event){
  event.preventDefault();await action('Seçtiğin bilgiler uygulanıyor…',async()=>{
    await prepareBook($('output-format').value);markReady();downloadPrepared();const report=prepared.data.report;status(report.errors||report.warnings?'Kitabın indirildi. Dosya kontrolündeki bulguları sağ panelde inceleyebilirsin.':'Seçimlerin uygulandı ve kitabın indirildi. Orijinal dosyan korunuyor.',false,true);
  });
}
async function loadDelivery(){
  try{
    delivery={...await(await api('/web/delivery/config')).json(),loaded:true};
    renderKindleGuide();
    $('mail-code-panel').hidden=!delivery.mail_codes;
    $('mail-admin-panel').hidden=!delivery.mail;$('mail-admin-panel').open=delivery.mail&&!delivery.mail_codes;
    $('mail-help').textContent=delivery.mail_preview?'Yerel önizleme: gerçek e-posta gönderilmez. Kod, aşağıdaki test posta kutusunda görünür.':delivery.mail_codes?'Her kitap için e-postana gelen ayrı bir kodla gönder.':delivery.mail?'Sunucunun özel gönderim anahtarıyla e-posta gönderimi açık.':'E-posta gönderimi bu sunucuda kapalı.';
    $('refresh-delivery').hidden=true;renderState();
  }catch{
    delivery.loaded=false;$('refresh-delivery').hidden=false;
    $('mail-help').textContent='Gönderim ayarları alınamadı. Bağlantı ayarını kontrol edip yeniden dene.';renderState();
  }
}
function deliveryMessage(message,error=false){status(message,error,true);}
async function deliveryAction(message,work){
  await action(message,async()=>{
    try{await work();}catch(error){
      if(['mail_code_expired','mail_code_used','mail_code_attempts','mail_code_binding_changed','mail_code_file_changed'].includes(error.code))clearCodeJob(error.message);
      if(error.retryAfter){resendUntil=Date.now()+error.retryAfter*1000;startCodeTimer();}
      throw error;
    }
  });
}
function clearCodeJob(message){
  const had=Boolean(codeJob);codeJob=null;codeRequest=null;
  if($('mail-code')){$('mail-code').value='';$('mail-code').disabled=true;}
  if(had&&message)$('mail-code-status').textContent=message;
  refreshCodeControls();
}
function refreshCodeControls(){
  if(!$('request-mail-code'))return;
  if(codeJob&&codeJob.expires<=Date.now()){
    codeJob=null;codeRequest=null;$('mail-code').value='';$('mail-code-status').textContent='Kodun süresi doldu. Bu dosya için yeni kod al.';
  }
  const validDate=!choices.published_date.use||!KunyeDates.error(inputValue('published_date'));
  const wait=Math.max(0,Math.ceil((resendUntil-Date.now())/1000));
  $('request-mail-code').disabled=!file||busy||!validDate||!delivery.mail_codes||wait>0;
  $('request-mail-code').textContent=wait?`Yeni kod için ${wait} sn bekle`:codeJob?'Yeni kod al':'Kod al';
  $('mail-code').disabled=!codeJob||busy;
  $('send-with-code').disabled=!file||busy||!validDate||!delivery.mail_codes||!codeJob||!/^[0-9]{6}$/.test($('mail-code').value);
  if(codeJob)$('mail-code-status').textContent=(codeJob.delivery==='unknown'?'Posta sonucu belirsiz; kod geldiyse yaz.':'Kod e-postana gönderildi.')+` ${Math.ceil((codeJob.expires-Date.now())/60000)} dakika kaldı · Yalnız bu kitap için geçerli.`;
}
function startCodeTimer(){if(!codeTimer)codeTimer=setInterval(refreshCodeControls,1000);}
function randomRequestId(){const bytes=new Uint8Array(16);crypto.getRandomValues(bytes);return Array.from(bytes,v=>v.toString(16).padStart(2,'0')).join('');}
function addressError(id){
  const input=$(id), value=input.value.trim();
  if(id==='code-recipient'){
    if(!value || !input.validity.valid || !value.toLowerCase().endsWith('@kindle.com'))
      return 'Amazon hesabındaki @kindle.com adresini gir.';
  }else if(!value || !input.validity.valid || value.toLowerCase().endsWith('@kindle.com')){
    return 'Kodu okuyabildiğin normal bir e-posta adresi gir.';
  }
  return '';
}
function markAddress(id,message){
  const hint=$(id+'-error');
  hint.textContent=message;
  hint.hidden=!message;
  $(id).setAttribute('aria-invalid',String(Boolean(message)));
}
function mailAddresses(){
  const ids=mailMode==='email'?['verification-email']:['verification-email','code-recipient'];
  for(const id of ids){
    const message=addressError(id);
    markAddress(id,message);
    if(message)throw new Error(message);
  }
  const email=$('verification-email').value.trim();
  return {email,recipient:mailMode==='email'?email:$('code-recipient').value.trim(),mode:mailMode};
}
async function prepareMailBook(){
  if(current?.input_format==='kepub')throw new Error('Kindle için standart EPUB seç. KEPUB dosyasını yeniden adlandırmak yeterli değildir.');
  const book=await prepareBook('original');if(book.blob.size>17*1024*1024)throw new Error('E-posta eki en fazla 17 MiB olabilir.');return book;
}
$('send-reader').addEventListener('click',()=>deliveryAction('Kobo için kitap hazırlanıyor…',async()=>{
  const code=$('reader-code').value.trim().toUpperCase();if(!/^[A-HJ-NP-Z2-9]{6}$/.test(code))throw new Error('Kobo ekranındaki 6 karakterli kodu yaz.');
  const book=await prepareBook($('output-format').value),form=new FormData();form.append('file',book.blob,book.name);form.append('options','{}');
  await api('/web/reader/send',{method:'POST',headers:{'X-Reader-Code':code},body:form});deliveryMessage('Kitap Kobo ekranında hazır. Oradaki indirme bağlantısına dokun. Oturum bitince sunucudaki dosya silinir.');
}));
$('send-mail').addEventListener('click',()=>deliveryAction('E-posta için EPUB hazırlanıyor…',async()=>{
  const recipient=$('mail-recipient').value.trim(),key=$('mail-key').value;
  if(!$('mail-recipient').checkValidity()||!recipient)throw new Error('Geçerli bir alıcı e-posta adresi yaz.');if(!key)throw new Error('Sunucu sahibinin belirlediği gönderim anahtarını yaz.');
  if(current?.input_format==='kepub')throw new Error('Kindle için standart EPUB seç. KEPUB dosyasını yeniden adlandırmak yeterli değildir.');
  const book=await prepareBook('original');if(book.blob.size>17*1024*1024)throw new Error('E-posta eki en fazla 17 MiB olabilir.');
  const signature=book.signature+'|'+recipient;
  if(mailRequest?.signature!==signature){const bytes=new Uint8Array(16);crypto.getRandomValues(bytes);mailRequest={signature,id:Array.from(bytes,v=>v.toString(16).padStart(2,'0')).join('')};}
  const form=new FormData();form.append('file',book.blob,book.name);form.append('options',JSON.stringify({recipient,request_id:mailRequest.id}));
  const result=await(await api('/web/mail/send',{method:'POST',headers:{'X-Kunye-Mail-Key':key},body:form})).json();
  deliveryMessage(result.preview?'Önizleme başarılı: EPUB eki ve alıcı doğrulandı. Gerçek e-posta gönderilmedi.':'Posta sunucusu EPUB’u kabul etti. Kindle’a ulaşması Amazon’un işlemine bağlı; gelen kutunu / cihazını kontrol et.');
}));
$('token').addEventListener('change',loadDelivery);
const pairedCode=location.hash.match(/^#reader=([A-HJ-NP-Z2-9]{6})$/);if(pairedCode){$('reader-code').value=pairedCode[1];history.replaceState(null,'',location.pathname+location.search);}

$('request-mail-code').addEventListener('click',()=>deliveryAction('Bu kitap için doğrulama kodu hazırlanıyor…',async()=>{
  const identity=mailAddresses(),book=await prepareMailBook();
  const signature=book.signature+'|'+identity.email+'|'+identity.recipient+'|'+identity.mode;
  if(codeRequest?.signature!==signature)codeRequest={signature,id:randomRequestId()};
  const form=new FormData();form.append('file',book.blob,book.name);form.append('options',JSON.stringify({...identity,request_id:codeRequest.id}));
  const result=await(await api('/web/mail/code/request',{method:'POST',body:form})).json();
  codeJob={id:result.challenge_id,signature,expires:Date.now()+result.expires_in*1000,delivery:result.delivery};codeRequest=null;
  resendUntil=Date.now()+(result.resend_after??60)*1000;$('mail-code').value='';startCodeTimer();
  deliveryMessage(result.delivery==='unknown'?'Posta sonucu belirsiz. Gelen kutunu kontrol et; kod geldiyse aşağıya yazabilirsin.':result.preview?'Deneme kodu test posta kutusunda hazır. Kodu aşağıdaki kutuya yaz.':'6 haneli kod e-postana gönderildi. Kodu aşağıya yaz.');
}));
$('send-with-code').addEventListener('click',()=>deliveryAction('Kod doğrulanıyor ve kitap gönderiliyor…',async()=>{
  if(!codeJob)throw new Error('Önce bu dosya için Kod al’a bas.');
  const identity=mailAddresses(),book=await prepareMailBook();
  const signature=book.signature+'|'+identity.email+'|'+identity.recipient+'|'+identity.mode;
  if(signature!==codeJob.signature){clearCodeJob('Dosya veya adres değişti. Yeni kod al.');throw new Error('Dosya veya adres değişti. Yeni kod al.');}
  const form=new FormData();form.append('file',book.blob,book.name);form.append('options',JSON.stringify({...identity,challenge_id:codeJob.id,code:$('mail-code').value}));
  const result=await(await api('/web/mail/code/send',{method:'POST',body:form})).json();
  clearCodeJob('Kod kullanıldı. İkinci kitap için yeni kod al.');
  deliveryMessage(result.preview?'Önizleme başarılı: bu kitap için kod kullanıldı. Gerçek e-posta gönderilmedi.':'Posta sunucusu kitabı kabul etti. Kod kullanıldı; ikinci kitap için yeni kod gerekir.');
}));
for(const id of ['verification-email','code-recipient'])$(id).addEventListener('input',()=>{
  if($(id).getAttribute('aria-invalid')==='true')markAddress(id,addressError(id));
  clearCodeJob('Adres değişti. Bu hedef için yeni kod al.');
});
$('mail-code').addEventListener('input',()=>{$('mail-code').value=$('mail-code').value.replace(/\D/g,'').slice(0,6);refreshCodeControls();});
$('mail-code').addEventListener('keydown',event=>{if(event.key==='Enter'&&!$('send-with-code').disabled){event.preventDefault();$('send-with-code').click();}});
$('refresh-delivery').addEventListener('click',loadDelivery);

buildRows();
installQueue();
installRepair();
const workStartup=installWork();
$('dismiss-notice').addEventListener('click',closeNotice);
bindDrop('dropzone','file',addBooks,true);bindDrop('manual-cover-dropzone','manual-cover-input',loadManualCover);
$('search-form').addEventListener('submit',search);$('edit-form').addEventListener('submit',exportBook);
$('fill-empty').addEventListener('click',()=>applyBulk(true));$('use-all').addEventListener('click',()=>applyBulk(false));
$('show-differences').addEventListener('click',()=>{differenceOnly=true;renderState();});$('show-all').addEventListener('click',()=>{differenceOnly=false;renderState();});
$('reveal-all').addEventListener('click',()=>{differenceOnly=false;renderState();});
$('cover-keep').addEventListener('click',()=>{coverUsed=false;invalidate();});$('cover-use').addEventListener('click',()=>{if(chosenCover().ready){coverUsed=true;invalidate();}});
for(const id of ['source-candidate','manual-candidate'])$(id).addEventListener('change',()=>{coverCandidate=$(id).value;invalidate();});
$('remove-manual-cover').addEventListener('click',()=>{if(busy)return;const wasManual=coverCandidate==='manual';clearManualCover();if(wasManual){coverCandidate='source';coverUsed=false;}invalidate();});
$('continue-manual').addEventListener('click',()=>{selectEditorView('edit');differenceOnly=false;renderState();$('title').focus();});
$('source-select').addEventListener('change',()=>{searchResults=null;$('continue-manual').hidden=true;$('results').replaceChildren(node('p','Bu kaynakta baskını ara.','empty-results'));$('result-count').textContent='0';$('source-label').textContent=sourceNames[$('source-select').value];invalidate();status('Kaynak değişti. Elle düzenlediğin alanlar korundu.');});
for(const id of ['output-format','upgrade-epub3'])$(id).addEventListener('change',()=>{invalidate();updateFormat();});
$('restore-original').addEventListener('click',()=>{
  if(!file||busy)return;for(const id of fields){Object.assign(choices[id],{use:false,manual:false,offered:false});setInput(id,original(id));}clearManualCover();coverCandidate='source';coverUsed=false;clearSelection();document.querySelectorAll('.result').forEach(el=>el.classList.remove('selected'));$('output-format').value='original';$('upgrade-epub3').checked=false;invalidate();updateFormat();status('İlk yüklenen bilgiler, kapak ve çıktı seçenekleri geri getirildi.');
});
renderState();

loadDelivery();
loadUpdateStatus();
