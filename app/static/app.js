'use strict';
const $ = id => document.getElementById(id);
const fields = ['title','authors','translators','publisher','isbn','published_date','language','description'];
const labels = {title:'Kitap adı',authors:'Yazarlar',translators:'Çevirmenler',publisher:'Yayınevi',isbn:'ISBN',published_date:'Yayın tarihi',language:'Dil',description:'Açıklama'};
const sourceNames = {kitapyurdu:'Kitapyurdu',kitapsec:'Kitapseç',all:'Tüm kaynaklar'};
let file=null, current=null, selected=null, busy=false, prepared=null, differenceOnly=false;
let coverUrl=null, coverId=null, coverHash=null, coverInfo=null, coverLoading=false, loadNumber=0;
let manualCover=null, manualUrl=null, manualInfo=null, manualHash=null, coverCandidate='source', coverUsed=false;
const choices=Object.fromEntries(fields.map(id=>[id,{use:false,manual:false,offered:false}]));
const errors={unauthorized:'Erişim anahtarı gerekli veya yanlış. Bağlantı ayarını kontrol et.',provider_busy:'Başka bir arama sürüyor. Biraz sonra tekrar dene.',editor_busy:'Başka bir kitap işleniyor. Biraz sonra tekrar dene.',provider_rate_limited:'İstek sınırına ulaşıldı. Biraz sonra tekrar dene.',source_rate_limited:'Kaynak istekleri geçici olarak sınırladı.',invalid_isbn:'ISBN kontrol basamağı geçersiz.',upload_too_large:'EPUB en fazla 25 MiB olabilir.',source_robots_disallowed:'Kaynak otomatik erişime izin vermiyor.',source_robots_unavailable:'Kaynağın erişim kuralları şu anda doğrulanamıyor.',source_access_refused:'Kaynak erişimi reddetti. Diğer kaynağı veya elle düzenlemeyi kullanabilirsin.',source_network_error:'Kaynağa bağlanılamadı.',source_timeout:'Kaynak yanıtı zaman aşımına uğradı.',search_deadline_exceeded:'Arama zaman aşımına uğradı. Biraz sonra tekrar dene.',source_search_markup_changed:'Kaynağın arama yapısı okunamadı. Diğer kaynağı deneyebilirsin.',source_book_markup_changed:'Kaynak kitap bilgisi okunamadı.',book_not_found:'Kitap kaydı bulunamadı.',query_author_or_isbn_required:'ISBN, kitap adı veya yazar gir.',same_origin_required:'Bu işlemi Künye’nin kendi sayfasından yap.'};

function node(tag,text,className){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(className)el.className=className;return el;}
function status(text,error=false){$('status').textContent=text;$('status').classList.toggle('error',error);}
function arrayField(id){return id==='authors'||id==='translators';}
function inputValue(id){return arrayField(id)?$(id).value.split('\n').map(v=>v.trim()).filter(Boolean):$(id).value.trim();}
function original(id){return current?.metadata[id]??(arrayField(id)?[]:'');}
function same(a,b){return JSON.stringify(a??'')===JSON.stringify(b??'');}
function nonempty(value){return Array.isArray(value)?value.length>0:Boolean(value?.trim());}
function display(value){return (Array.isArray(value)?value.join('\n'):value)||'—';}
function setInput(id,value){$(id).value=Array.isArray(value)?value.join('\n'):(value||'');}
function metadata(){return Object.fromEntries(fields.map(id=>[id,choices[id].use?inputValue(id):original(id)]));}
function imageLabel(info){return info?`${info.width} × ${info.height} px · ${info.format==='JPEG'?'JPG':info.format} · ${info.bytes>=1000000?(info.bytes/1000000).toFixed(2)+' MB':Math.max(1,Math.round(info.bytes/1000))+' KB'}`:'Ölçü bilgisi yok';}
function chosenCover(){return coverCandidate==='manual'?{url:manualUrl,info:manualInfo,hash:manualHash,ready:Boolean(manualCover)}:{url:coverUrl,info:coverInfo,hash:coverHash,ready:Boolean(coverId)};}
function coverChanged(){return coverUsed&&chosenCover().ready&&(!current?.cover_sha256||current.cover_sha256!==chosenCover().hash);}
function exportOptions(){return {metadata:metadata(),preserve_published_date:!choices.published_date.use,cover_provider_id:coverUsed&&coverCandidate==='source'?coverId:null,expected_cover_sha256:coverUsed?chosenCover().hash:null,upgrade_epub3:$('upgrade-epub3').checked};}
function fingerprint(){return JSON.stringify({options:exportOptions(),format:$('output-format').value});}
function invalidate(){prepared=null;$('output-report').hidden=true;renderState();}

async function api(path,options={}){
  const headers=new Headers(options.headers||{});headers.set('X-BookOrbit-Web','1');
  const token=$('token').value.trim().replace(/^Bearer\s+/i,'');if(token)headers.set('Authorization','Bearer '+token);
  const response=await fetch(path,{...options,headers,credentials:'omit',cache:'no-store'});
  if(!response.ok){let body={};try{body=await response.json();}catch{}const delay=response.headers.get('retry-after');throw new Error((body.message||errors[body.error]||'İşlem tamamlanamadı. Dosyayı ve kaynak erişimini kontrol et.')+(delay?` (${delay} saniye sonra yeniden deneyebilirsin.)`:''));}
  return response;
}
async function action(message,work){
  if(busy)return;busy=true;$('workspace').inert=true;$('action-bar').inert=true;renderState();status(message);
  try{await work();}catch(error){status(error.message||'İşlem tamamlanamadı.',true);}
  finally{busy=false;$('workspace').inert=false;$('action-bar').inert=false;renderState();}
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
    input.maxLength=id==='description'?50000:id==='title'||id==='publisher'?1000:id==='isbn'||id==='published_date'?64:id==='language'?50:15050;
    if(input.tagName==='TEXTAREA')input.rows=id==='description'?6:2;else input.type='text';
    input.placeholder=arrayField(id)?'Her satıra bir kişi':id==='published_date'?'GG.AA.YYYY veya YYYY-AA-GG':id==='language'?'tr veya tr-TR':'Elle düzenleyebilirsin';
    input.addEventListener('input',()=>{choices[id].manual=true;choices[id].use=true;invalidate();});
    const note=node('p','Bir baskı seç veya bilgiyi elle düzenle.','field-note');note.id='note-'+id;proposed.append(input,note);grid.append(before,proposed);row.append(heading,grid);$('comparison-fields').append(row);
  }
}

function renderState(){
  let differences=0,changes=0,visible=0;
  for(const id of fields){
    const choice=choices[id],different=Boolean(file)&&!same(original(id),inputValue(id)),changed=Boolean(file)&&choice.use&&different;
    if(different)differences++;if(changed)changes++;
    const row=$('row-'+id);row.classList.toggle('used',changed);row.classList.toggle('different',different);row.hidden=differenceOnly&&!different;if(!row.hidden)visible++;
    $('before-'+id).textContent=display(original(id));$('state-'+id).textContent=!file?'Bekliyor':changed?'Kullanılacak':choice.use?'Aynı bilgi':different?'Farklı':'Korunuyor';
    $('keep-'+id).setAttribute('aria-pressed',String(!choice.use));$('use-'+id).setAttribute('aria-pressed',String(choice.use));
    $('use-'+id).disabled=!file||(!choice.offered&&!choice.manual);
    $('note-'+id).textContent=choice.manual?'Elle düzenlendi · '+(choice.use?'Kullan seçili.':'Koru seçili.'):choice.offered?(arrayField(id)?'Her satıra bir kişi · İstersen düzenleyebilirsin.':'Kaynak önerisi · İstersen düzenleyebilirsin.'):selected?'Kaynakta bu alan yok. Elle düzenleyebilirsin.':'Bir baskı seç veya bilgiyi elle düzenle.';
    if(id==='published_date')$('note-'+id).textContent+=' GG.AA.YYYY tarihleri Kullan seçildiğinde indirmede YYYY-AA-GG biçimine çevrilir.';
  }
  $('difference-count').textContent=String(differences);$('no-differences').hidden=!differenceOnly||visible>0;
  $('show-differences').setAttribute('aria-pressed',String(differenceOnly));$('show-all').setAttribute('aria-pressed',String(!differenceOnly));
  $('search').disabled=!file||busy;$('restore-original').disabled=!file||busy;$('check-book').disabled=!file||busy;
  $('fill-empty').disabled=!selected||busy;$('use-all').disabled=!selected||busy||coverLoading;
  $('download').disabled=!file||busy;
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
}

function clearManualCover(){manualCover=null;manualInfo=null;manualHash=null;if(manualUrl)URL.revokeObjectURL(manualUrl);manualUrl=null;$('manual-cover-image').removeAttribute('src');}
function clearSourceCover(){loadNumber++;coverLoading=false;coverId=null;coverInfo=null;coverHash=null;if(coverUrl)URL.revokeObjectURL(coverUrl);coverUrl=null;$('found-cover').removeAttribute('src');if(coverCandidate==='source')coverUsed=false;}
function resetSourceFields(){for(const id of fields){if(choices[id].manual)continue;choices[id].use=false;choices[id].offered=false;setInput(id,original(id));}}
function clearSelection(){selected=null;clearSourceCover();resetSourceFields();$('match-link').hidden=true;$('proposed-heading').textContent='YENİ BİLGİ · ELLE DÜZENLEYEBİLİRSİN';$('match-details').textContent=file?'Baskı seçebilir veya bilgileri elle düzenleyebilirsin.':'Kitabını yükledikten sonra elle düzenleyebilir veya bir baskı seçebilirsin.';}

async function loadFile(candidate){
  if(!candidate||busy)return;
  if(!/\.(?:epub|kepub)$/i.test(candidate.name)||candidate.size>25*1024*1024){status('En fazla 25 MiB boyutunda bir EPUB veya KEPUB seç.',true);return;}
  await action('Kitabın okunuyor…',async()=>{
    const fd=new FormData();fd.append('file',candidate);const data=await(await api('/web/epub/read',{method:'POST',body:fd})).json();
    file=candidate;current=data;prepared=null;document.body.classList.add('has-book');clearManualCover();coverCandidate='source';coverUsed=false;
    for(const id of fields){Object.assign(choices[id],{use:false,manual:false,offered:false});setInput(id,original(id));}clearSelection();
    $('dropzone').hidden=true;$('book-preview').hidden=false;$('book-title').textContent=data.metadata.title||'Kitabın';$('filename').textContent=candidate.name;
    for(const id of ['book-thumb','current-cover']){$(id).hidden=!data.cover;$(id).src=data.cover||'';}$('no-current-cover').hidden=Boolean(data.cover);$('current-cover-info').textContent=data.cover_info?imageLabel(data.cover_info):'Ölçü bilgisi yok';
    $('version').textContent=(data.input_format==='kepub'?'KEPUB · ':'')+'EPUB '+data.epub_version;$('metadata-fields').disabled=false;
    $('search-isbn').value=data.metadata.isbn||'';$('search-title').value=data.metadata.title||'';$('search-author').value=(data.metadata.authors||[]).join(' ');
    $('results').replaceChildren(node('p','Arama sonuçları burada görünecek.','empty-results'));$('result-count').textContent='0';
    $('output-format').value='original';$('upgrade-epub3').checked=false;$('upgrade-epub3').disabled=data.epub_version.startsWith('3.');updateFormat();
    $('source-report').replaceChildren(node('p','Yüklenen kitabın arşivini, içindekilerini ve bağlantılarını kontrol edebilirsin.','hint'));$('output-report').hidden=true;
    status('Kitabın hazır. Baskını bul veya sağdaki bilgileri elle düzenle.');
  });
}

function bindDrop(zone,input,handler){
  $(input).addEventListener('change',()=>{handler($(input).files[0]);$(input).value='';});
  $(zone).addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();$(input).click();}});
  for(const type of ['dragenter','dragover'])$(zone).addEventListener(type,event=>{event.preventDefault();$(zone).classList.add('dragover');});
  for(const type of ['dragleave','drop'])$(zone).addEventListener(type,event=>{event.preventDefault();$(zone).classList.remove('dragover');});
  $(zone).addEventListener('drop',event=>handler(event.dataTransfer.files[0]));
}

async function selectBook(book,button){
  if(busy||!file)return;
  clearSourceCover();selected=book;resetSourceFields();const sequence=loadNumber;
  document.querySelectorAll('.result').forEach(el=>el.classList.toggle('selected',el===button));
  const source=book.providerId.split(':')[0];$('proposed-heading').textContent=(sourceNames[source]||'KAYNAK').toLocaleUpperCase('tr')+' · ELLE DÜZENLEYEBİLİRSİN';
  $('match-details').textContent=[book.title,(book.authors||[]).join(', '),book.publisher,book.pages?book.pages+' sayfa':null].filter(Boolean).join(' · ');
  const url=new URL(book.url);$('match-link').href=url.protocol==='https:'&&['www.kitapyurdu.com','www.kitapsec.com'].includes(url.hostname)?url.href:'#';$('match-link').textContent=(sourceNames[source]||'Kaynak')+' ↗';$('match-link').hidden=false;
  const proposal={title:book.title,authors:book.authors,translators:book.translators,publisher:book.publisher,isbn:book.isbn13||book.isbn10,published_date:book.publishedDate||book.publishedYear,language:book.languageCode,description:book.description};
  for(const id of fields){choices[id].offered=nonempty(proposal[id]);if(!choices[id].manual)setInput(id,choices[id].offered?proposal[id]:original(id));}
  coverLoading=Boolean(book.cover&&current.can_replace_cover!==false);invalidate();status('Baskı seçildi. İstediğin alanlarda Kullan, diğerlerinde Koru seç.');
  if(!coverLoading)return;
  try{
    const response=await api('/web/cover/'+encodeURIComponent(book.providerId)),blob=await response.blob();
    if(sequence!==loadNumber)return;
    coverUrl=URL.createObjectURL(blob);coverId=book.providerId;coverHash=response.headers.get('x-cover-sha256');coverInfo={width:Number(response.headers.get('x-image-width')),height:Number(response.headers.get('x-image-height')),bytes:Number(response.headers.get('x-image-bytes')),format:response.headers.get('x-image-format')};$('found-cover').src=coverUrl;
    if(!manualCover)coverCandidate='source';
  }catch{if(sequence===loadNumber)status('Bilgiler hazır. Kaynak kapağı alınamadı; kapak yükleyebilir veya mevcut kapağı koruyabilirsin.');}
  finally{if(sequence===loadNumber){coverLoading=false;renderState();}}
}

async function search(event){
  event.preventDefault();await action((sourceNames[$('source-select').value]||'Kaynak')+' üzerinde aranıyor…',async()=>{
    if(!file)throw new Error('Önce bir EPUB veya KEPUB seç.');
    const params=new URLSearchParams({source:$('source-select').value,query:$('search-title').value.trim(),author:$('search-author').value.trim(),isbn:$('search-isbn').value.trim(),limit:'5'});
    const data=await(await api('/web/search?'+params)).json();clearSelection();invalidate();$('results').replaceChildren();$('result-count').textContent=String(data.matches.length);
    for(const book of data.matches){const button=node('button',undefined,'result');button.type='button';button.append(node('strong',book.title),node('span',[(book.authors||[]).join(', '),book.publisher,book.pages?book.pages+' sayfa':null].filter(Boolean).join(' · ')),node('span',(sourceNames[book.providerId.split(':')[0]]||'Kaynak')+' · '+(book.isbn13||book.isbn10||'ISBN yok'),'result-source'));button.addEventListener('click',()=>selectBook(book,button));$('results').append(button);}
    if(!data.matches.length)$('results').append(node('p','Sonuç bulunamadı. ISBN, kitap adı ve yazarı kontrol et.','empty-results'));
    status(data.matches.length?`${data.matches.length} baskı bulundu. Karşılaştırmak için birini seç.`+(data.partial?' Bazı kaynaklara erişilemedi; bulunan sonuçlar gösteriliyor.':''):'Sonuç bulunamadı. Bilgileri elle de düzenleyebilirsin.');
  });
}

function applyBulk(onlyEmpty){
  if(!selected||busy)return;
  for(const id of fields){if((choices[id].offered||choices[id].manual)&&(!onlyEmpty||!nonempty(original(id))))choices[id].use=true;}
  if(coverId&&(!onlyEmpty||!current.has_cover)){coverCandidate='source';coverUsed=true;}
  invalidate();status(onlyEmpty?'Boş alanlar için kaynak önerileri seçildi.':'Kaynakta bulunan alanlar ve hazır kapak seçildi. Seçimleri tek tek değiştirebilirsin.');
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
function renderReport(target,report){
  target.replaceChildren();target.append(node('p',report.errors?`${report.errors} hata · ${report.warnings} uyarı`:report.warnings?`${report.warnings} uyarı`:'Denetlenen alanlarda sorun bulunmadı','report-badge '+(report.errors?'has-errors':report.warnings?'has-warnings':'is-clear')));
  const stats=report.stats;target.append(node('p',`${stats.files} dosya · ${stats.reading_order} okuma öğesi · ${stats.images} görsel · ${stats.checked_documents} belge denetlendi`,'report-stats'));
  if(report.issues.length){const details=node('details'),summary=node('summary','Bulguları göster'),list=node('ul',undefined,'report-issues');details.open=report.errors>0;for(const issue of report.issues){const item=node('li');item.append(node('span',(issue.severity==='error'?'Hata: ':'Uyarı: ')+issue.message));if(issue.file)item.append(node('small',issue.file,'issue-file'));list.append(item);}details.append(summary,list);target.append(details);}
  if(report.issues_truncated)target.append(node('p','İlk 100 bulgu gösteriliyor.','hint'));target.append(node('p',report.scope,'report-scope'));
}

function downloadPrepared(){
  if(!prepared||prepared.fingerprint!==fingerprint())throw new Error('Seçimler değişti. Dosyayı yeniden hazırla.');
  const url=URL.createObjectURL(prepared.blob),link=node('a');link.href=url;link.download=prepared.name;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
async function exportBook(event){
  event.preventDefault();await action('Seçtiğin bilgiler uygulanıyor…',async()=>{
    if(!file)throw new Error('Önce bir EPUB veya KEPUB seç.');if(!metadata().title.trim())throw new Error('Kitap adı boş bırakılamaz.');
    const signature=fingerprint();
    if(prepared?.fingerprint!==signature){
      const form=new FormData();form.append('file',file);form.append('options',JSON.stringify(exportOptions()));if(coverUsed&&coverCandidate==='manual'&&manualCover)form.append('cover',manualCover);
      const response=await api('/web/epub/export',{method:'POST',body:form});let blob=await response.blob();
      const match=(response.headers.get('content-disposition')||'').match(/filename\*=UTF-8''([^;]+)/i);let name=match?decodeURIComponent(match[1]):'kitap-metadata.epub';
      if($('output-format').value==='kepub'){
        const {convertToKepub}=await import('/assets/kepub.js');blob=await convertToKepub(blob,percent=>status(`Kobo KEPUB hazırlanıyor… %${percent}`));name=name.replace(/(?:\.kepub)?\.epub$/i,'.kepub.epub');
      }
      status('İndirilecek dosya kontrol ediliyor…');const check=new FormData();check.append('file',blob,name);const data=await(await api('/web/epub/check',{method:'POST',body:check})).json();prepared={blob,name,data,fingerprint:signature};
    }
    renderReport($('output-report'),prepared.data.report);$('output-report').prepend(node('h3','Hazırlanan dosyanın kontrolü'));$('output-report').hidden=false;
    downloadPrepared();const report=prepared.data.report;status(report.errors||report.warnings?'Kitabın indirildi. Dosya kontrolündeki bulguları sağ panelde inceleyebilirsin.':'Seçimlerin uygulandı ve kitabın indirildi. Orijinal dosyan korunuyor.');
  });
}

buildRows();
bindDrop('dropzone','file',loadFile);bindDrop('manual-cover-dropzone','manual-cover-input',loadManualCover);
$('search-form').addEventListener('submit',search);$('edit-form').addEventListener('submit',exportBook);
$('fill-empty').addEventListener('click',()=>applyBulk(true));$('use-all').addEventListener('click',()=>applyBulk(false));
$('show-differences').addEventListener('click',()=>{differenceOnly=true;renderState();});$('show-all').addEventListener('click',()=>{differenceOnly=false;renderState();});
$('cover-keep').addEventListener('click',()=>{coverUsed=false;invalidate();});$('cover-use').addEventListener('click',()=>{if(chosenCover().ready){coverUsed=true;invalidate();}});
for(const id of ['source-candidate','manual-candidate'])$(id).addEventListener('change',()=>{coverCandidate=$(id).value;invalidate();});
$('remove-manual-cover').addEventListener('click',()=>{if(busy)return;const wasManual=coverCandidate==='manual';clearManualCover();if(wasManual){coverCandidate='source';coverUsed=false;}invalidate();});
$('source-select').addEventListener('change',()=>{clearSelection();$('results').replaceChildren(node('p','Bu kaynakta baskını ara.','empty-results'));$('result-count').textContent='0';$('source-label').textContent=sourceNames[$('source-select').value];invalidate();status('Kaynak değişti. Elle düzenlediğin alanlar korundu.');});
for(const id of ['output-format','upgrade-epub3'])$(id).addEventListener('change',()=>{invalidate();updateFormat();});
$('restore-original').addEventListener('click',()=>{
  if(!file||busy)return;for(const id of fields){Object.assign(choices[id],{use:false,manual:false,offered:false});setInput(id,original(id));}clearManualCover();coverCandidate='source';coverUsed=false;clearSelection();document.querySelectorAll('.result').forEach(el=>el.classList.remove('selected'));$('output-format').value='original';$('upgrade-epub3').checked=false;invalidate();updateFormat();status('İlk yüklenen bilgiler, kapak ve çıktı seçenekleri geri getirildi.');
});
$('check-book').addEventListener('click',()=>action('Yüklenen kitap kontrol ediliyor…',async()=>{if(!file)return;const form=new FormData();form.append('file',file);const data=await(await api('/web/epub/check',{method:'POST',body:form})).json();renderReport($('source-report'),data.report);status('Yüklenen kitabın kontrol raporu hazır.');}));
renderState();
