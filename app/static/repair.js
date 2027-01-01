'use strict';
let healthTarget = 'source';

function renderHealthTarget(target = healthTarget) {
  const hasOutput = Boolean(prepared?.data?.report);
  healthTarget = target;
  $('health-output-button').disabled = !file || busy;
  $('output-report').hidden = !hasOutput;
  $('health-output-standard').hidden = !hasOutput;
  $('health-output-empty').hidden = hasOutput;
  $('prepare-health-output').hidden = hasOutput;
  $('prepare-health-output').disabled = !file || busy;
  for (const key of ['source','output']) {
    const selected = key === healthTarget;
    $('health-' + key + '-button').setAttribute('aria-pressed', String(selected));
    $('health-' + key + '-pane').hidden = !selected;
  }
}

function healthOverview(report, data) {
  const stats = report.stats;
  const metadata = data?.metadata;
  const coreFields = metadata && [metadata.title, metadata.authors?.length, metadata.language, metadata.isbn];
  const cover = data?.cover_info;
  const coverMissing = report.issues.some(issue=>issue.code==='cover_missing');
  const coverSize = cover ? `${cover.width} × ${cover.height} px` :
    coverMissing ? 'Kapak bulunamadı' : 'Ölçü bilgisi yok';
  const fileType = data?.epub_version ? `EPUB ${data.epub_version}` : 'EPUB';
  const format = data?.input_format === 'kepub' ? 'KEPUB · ' + fileType : fileType;
  const rows = [
    ['Metaveri', ['metadata'], coreFields ? `${coreFields.filter(Boolean).length} / 4 alan dolu` : 'Temel alanlar'],
    ['EPUB yapısı', ['archive','structure'], `${format} · ${stats.reading_order} okuma öğesi`],
    ['Kapak', ['cover'], coverSize, !cover],
    ['İçindekiler', ['navigation'], 'Yapı ve bağlantılar'],
    ['Kitap içi bağlantılar', ['links'], Number.isInteger(stats.internal_links) ? `${stats.internal_links} bağlantı` : 'Bağlantı hedefleri'],
    ['Görseller ve kaynaklar', ['resources'], `${stats.images} görsel`],
    ['Gömülü yazı tipleri', ['fonts'], Number.isInteger(stats.fonts) ? `${stats.fonts} yazı tipi dosyası` : 'Dosya sayısı bilinmiyor', true],
  ];
  const list = node('dl',undefined,'health-overview');
  for (const [label, groups, detail, informational] of rows) {
    let errors=0,warnings=0;
    for (const group of groups) {
      const counts = report.groups?.[group];
      errors += counts?.errors ?? report.issues.filter(i=>i.group===group&&i.severity==='error').length;
      warnings += counts?.warnings ?? report.issues.filter(i=>i.group===group&&i.severity==='warning').length;
    }
    const state = errors ? 'error' : warnings ? 'warning' : informational || report.complete===false ? 'info' : 'clear';
    const totals = [errors && `${errors} hata`, warnings && `${warnings} uyarı`].filter(Boolean);
    const row = node('div',undefined,'health-row');
    row.dataset.state = state;
    const title = node('dt');
    const icon = node('span',state==='clear'?'✓':state==='info'?'·':'!','health-row-icon');
    icon.setAttribute('aria-hidden','true');
    title.append(icon,node('span',label));
    const value = node('dd');
    if(totals.length) value.append(node('strong',totals.join(' · ')));
    value.append(node('span',detail));
    row.append(title,value);
    list.append(row);
  }
  return list;
}

function renderReport(target, report, data = current) {
  const quality = report.quality;
  const scored = Number.isInteger(quality?.score);
  const state = report.errors ? 'error' : report.warnings ? 'warning' : report.complete===false ? 'info' : 'clear';
  const hero = node('div',undefined,'health-score');
  hero.dataset.state = state;
  const caption = node('div');
  caption.append(node('strong','Teknik puan'));
  const statusText = report.errors || report.warnings ? `${report.errors} hata · ${report.warnings} uyarı` :
    report.complete===false ? 'Kısmi denetim' : 'Denetlenen alanlarda sorun bulunmadı';
  caption.append(node('span',statusText,'health-score-status'));
  const total = node('div',undefined,'health-score-total');
  total.append(node('strong',scored?String(quality.score):'—'));
  if(scored) total.append(node('span','/ 100'));
  hero.append(caption,total);
  target.replaceChildren(hero);
  if(scored) {
    const bar=node('progress',undefined,'health-meter');
    bar.max=100;
    bar.value=quality.score;
    bar.dataset.state=state;
    bar.setAttribute('aria-label','Teknik puan');
    target.append(bar);
  }else if(quality) target.append(node('p','Kısmi denetimde puan hesaplanmaz.','hint'));
  target.append(healthOverview(report,data));
  const stats=report.stats;
  target.append(node('p',`${stats.files} dosya · ${stats.checked_documents} belge denetlendi`,'report-stats'));
  if(report.issues.length) target.append(reportIssues(report.issues,'Bulguları göster',report.errors>0,true));
  if(report.issues_truncated) target.append(node('p','İlk 100 bulgu gösteriliyor.','hint'));
  if(scored && (quality.error_deduction || quality.warning_deduction)) {
    target.append(node('p',`Puan kesintisi · Hatalar −${quality.error_deduction} · Uyarılar −${quality.warning_deduction}`,'report-stats'));
  }
}

function renderRepairState(){
  renderHealthTarget();
  const reports=[activeEntry?.sourceReport,prepared?.data?.report];
  const repairable=reports.some(report=>report?.issues?.some(issue=>
    ['invalid_xml','broken_anchor','broken_link'].includes(issue.code)));
  const last=activeEntry?.contentEdits?.at(-1);
  const repair=latestContentEdit('repair');
  $('repair-book').disabled=!file||busy||!repairable;
  $('undo-repair').hidden=last ? last.kind!=='repair' : !activeEntry?.repairFile;
  $('undo-repair').disabled=busy;
  $('repair-status').textContent=repair?.summary||activeEntry?.repairSummary||'XHTML yazım hataları ve hedefi doğrulanabilen kopuk bağlantılar çalışma kopyasında düzeltilebilir.';
  $('epubcheck-book').disabled=!file||busy;
  $('epubcheck-output-button').disabled=!prepared||busy;
  $('epubcheck-output').hidden=!prepared?.epubcheck;
  updateTypographyControls();
}

function latestContentEdit(kind){
  return activeEntry?.contentEdits?.findLast(edit=>edit.kind===kind);
}

function setWorkingCopyReport(data){
  activeEntry.sourceReport=data?.report||null;
  activeEntry.epubcheck=null;
  activeEntry.typographyScan=null;
  if(data)renderReport($('source-report'),data.report,data);
  else $('source-report').replaceChildren(node('p','Çalışma kopyasını yeniden kontrol edebilirsin.','hint'));
  renderSourceHealth();
  invalidate();
}

async function epubReport(blob, filename, endpoint='check'){
  const form=new FormData();
  form.append('file',blob,filename);
  return (await api('/web/epub/'+endpoint,{method:'POST',body:form})).json();
}

async function checkWorkingBook(){
  if(!file||busy)return;
  await action('Kitap kontrol ediliyor…',async()=>{
    const data=await epubReport(workingFile(),file.name);
    activeEntry.sourceReport=data.report;
    renderReport($('source-report'),data.report,data);
    status('Kitabın sağlık raporu hazır.');
  });
}

function renderRepairComparison(){
  const summary=$('repair-comparison');
  const before=latestContentEdit('repair')?.before||activeEntry?.repairBefore,after=activeEntry?.sourceReport;
  summary.hidden=!(before&&after);
  if(summary.hidden){summary.replaceChildren();return;}
  const compare=(label,report)=>{
    const item=node('div');
    item.append(node('strong',label),node('p',report.errors+' hata · '+report.warnings+' uyarı'));
    if(Number.isInteger(report.quality?.score))item.append(node('p','Teknik puan '+report.quality.score+'/100','hint'));
    return item;
  };
  summary.replaceChildren(compare('Onarım öncesi',before),compare('Onarım sonrası',after));
}

function renderEpubCheck(target,result,title){
  target.hidden=!result;
  if(!result){target.replaceChildren();return;}
  const severe=result.fatal+result.errors;
  const label=result.passed?'EPUBCheck geçti':'EPUBCheck hata buldu';
  target.replaceChildren(
    node('h5',title),
    node('p',label+' · '+severe+' hata · '+result.warnings+' uyarı',
      'report-badge '+(severe?'has-errors':result.warnings?'has-warnings':'is-clear')),
    node('p','EPUBCheck '+result.version,'report-stats')
  );
  if(result.issues.length)target.append(reportIssues(result.issues,'EPUBCheck bulgularını göster',severe>0));
  if(result.issues_truncated)target.append(node('p','Bulguların bir bölümü gösteriliyor.','hint'));
}

function renderSourceHealth(){
  renderRepairComparison();
  renderTypography();
  renderEpubCheck($('epubcheck-source'),activeEntry?.epubcheck,'Çalışma kopyası');
  $('epubcheck-status').textContent='';
  $('epubcheck-output-status').textContent='';
}

async function checkWithEpubCheck(output){
  if(!file||busy||(output&&!prepared))return;
  await action('EPUBCheck çalışıyor…',async()=>{
    const statusLine=$(output?'epubcheck-output-status':'epubcheck-status');
    statusLine.textContent='EPUBCheck çalışıyor…';
    try{
      const book=output?prepared:null;
      const result=await epubReport(book?.blob||workingFile(),book?.name||file.name,'epubcheck');
      if(book){
        book.epubcheck=result;
        renderEpubCheck($('epubcheck-output'),result,'Hazırlanan dosya');
      }else{
        activeEntry.epubcheck=result;
        renderEpubCheck($('epubcheck-source'),result,'Çalışma kopyası');
      }
      statusLine.textContent='Denetim tamamlandı.';
      status('EPUBCheck raporu hazır.');
    }catch(error){
      statusLine.textContent=error.message;
      throw error;
    }
  });
}

async function repairBook(){
  if(!file||busy)return;
  await action('Kitap onarımı deneniyor…',async()=>{
    const previous=activeEntry.contentEdits?.at(-1);
    const before=(previous?.kind==='repair'&&previous.before)||activeEntry.repairBefore||activeEntry.sourceReport||
      (await epubReport(workingFile(),file.name)).report;
    const form=new FormData();form.append('file',workingFile(),file.name);
    const response=await api('/web/epub/repair',{method:'POST',body:form});
    const candidate=await response.blob(),count=Number(response.headers.get('X-Repair-Files')),edits=Number(response.headers.get('X-Repair-Edits'));
    if(!Number.isSafeInteger(count)||count<1||!Number.isSafeInteger(edits)||edits<1)throw new Error('Onarım sonucu doğrulanamadı. Mevcut dosyan değiştirilmedi.');
    const data=await epubReport(candidate,file.name);
    const summary=count+' dosyada '+edits+' düzeltme uygulandı. Kalan hata sayısı '+data.report.errors+'.';
    const history=activeEntry.contentEdits||[];
    if(previous?.kind==='repair')history.pop();
    history.push({kind:'repair',blob:candidate,summary,before});
    activeEntry.contentEdits=history;
    setWorkingCopyReport(data);
    const blocked=blocksBatchExport(data.report);
    if(blocked){activeEntry.stage='error';activeEntry.message='Onarım denendi · '+data.report.errors+' hata kaldı';}
    renderState();
    status(summary+(blocked?' İstersen bu kitabı atlayıp devam et.':' Şimdi Uygula ve sıradaki ile devam edebilirsin.'),blocked,true);
  });
}
function undoRepair(){
  if(!activeEntry||busy)return;
  const last=activeEntry.contentEdits?.at(-1);
  if(last){
    if(last.kind!=='repair')return;
    activeEntry.contentEdits.pop();
  }else{
    activeEntry.repairFile=null;activeEntry.repairSummary='';activeEntry.repairBefore=null;
  }
  setWorkingCopyReport(null);
  status('Onarım geri alındı. Metaveri ve kapak seçimlerin korundu.',false,true);
}
function installRepair(){
  $('health-source-button').addEventListener('click',()=>renderHealthTarget('source'));
  $('health-output-button').addEventListener('click',()=>renderHealthTarget('output'));
  $('prepare-health-output').addEventListener('click',()=>action('Çıktı hazırlanıyor…',async()=>{
    await prepareBook($('output-format').value);
    status('Hazırlanan dosyanın sağlık raporu hazır.');
  }));
  $('repair-book').addEventListener('click',repairBook);
  $('undo-repair').addEventListener('click',undoRepair);
  $('check-book').addEventListener('click',checkWorkingBook);
  $('epubcheck-book').addEventListener('click',()=>checkWithEpubCheck(false));
  $('epubcheck-output-button').addEventListener('click',()=>checkWithEpubCheck(true));
}

const typographyLabels = {
  spaces: 'Fazla boşluk',
  punctuation: 'Noktalama boşluğu',
  quotes: 'Türkçe çift tırnak',
  empty_paragraph: 'Art arda boş paragraf',
  split_word: 'Satır sonunda bölünmüş olabilecek sözcük',
  page_number: 'Sayfa numarası olabilecek satır',
};

function updateTypographyControls() {
  const scan = activeEntry?.typographyScan;
  const count = scan?.selected.size || 0;
  $('scan-typography').disabled = !file || busy;
  $('apply-typography').disabled = !count || busy;
  $('apply-typography').textContent = count ? 'Seçilenleri uygula (' + count + ')' : 'Seçilenleri uygula';
  $('undo-typography').hidden = activeEntry?.contentEdits?.at(-1)?.kind !== 'typography';
  $('undo-typography').disabled = busy;
}

function renderTypography() {
  const scan = activeEntry?.typographyScan;
  const list = $('typography-findings');
  list.replaceChildren();
  list.hidden = !scan?.result.findings.length;
  $('typography-actions').hidden = !scan?.result.findings.some(item => item.after !== null);
  const status = $('typography-status');
  const previous = latestContentEdit('typography')?.summary;
  if (!scan) {
    status.textContent = previous || '';
    updateTypographyControls();
    return;
  }
  const {findings, checked, skipped, limited} = scan.result;
  const review = findings.filter(item => item.after === null).length;
  status.textContent = [
    previous,
    `${checked} bölüm tarandı · ${findings.length - review} öneri · ${review} inceleme bulgusu.`,
    skipped ? `${skipped} bölüm taranamadı.` : '',
    limited ? 'Tarama sınırına ulaşıldı. Listede bulunan önerileri inceleyebilirsin.' : '',
  ].filter(Boolean).join(' ');
  for (const finding of findings) {
    const item = node('li', undefined, 'typography-finding');
    const title = finding.rules.map(rule => typographyLabels[rule]).join(' · ');
    if (finding.after !== null) {
      const label = node('label', undefined, 'typography-choice');
      const checkbox = node('input');
      checkbox.type = 'checkbox';
      checkbox.checked = scan.selected.has(finding.id);
      checkbox.addEventListener('change', () => {
        if (checkbox.checked) scan.selected.add(finding.id);
        else scan.selected.delete(finding.id);
        updateTypographyControls();
      });
      label.append(checkbox, node('strong', title));
      item.append(label);
    } else {
      item.append(node('strong', 'İncele · ' + title));
    }
    item.append(node('p', finding.path + ' · paragraf ' + finding.paragraph, 'hint typography-location'));
    const comparison = node('div', undefined, 'typography-comparison');
    const before = node('div');
    before.append(node('strong', finding.after === null ? 'Metin' : 'Önce'), node('p', finding.before.trim() ? finding.before : 'Boş paragraf'));
    comparison.append(before);
    if (finding.after !== null) {
      const after = node('div');
      after.append(node('strong', 'Öneri'), node('p', finding.after || 'Boş paragraf kaldırılır.'));
      comparison.append(after);
    }
    item.append(comparison);
    list.append(item);
  }
  updateTypographyControls();
}

async function scanTypography() {
  if (!file || busy) return;
  await action('Türkçe tipografi taranıyor…', async () => {
    const source = workingFile();
    const result = await epubReport(source, file.name, 'typography');
    activeEntry.typographyScan = {source, result, selected: new Set()};
    renderTypography();
    status('Tipografi taraması tamamlandı.');
  });
}

async function applyTypography() {
  const scan = activeEntry?.typographyScan;
  if (!scan?.selected.size || scan.source !== workingFile() || busy) return;
  let applied = false;
  await action('Seçilen tipografi önerileri uygulanıyor…', async () => {
    const form = new FormData();
    form.append('file', scan.source, file.name);
    form.append('options', JSON.stringify({revision: scan.result.revision, selected: [...scan.selected]}));
    const response = await api('/web/epub/typography', {method: 'POST', body: form});
    const blob = await response.blob();
    const data = await epubReport(blob, file.name);
    const summary = scan.selected.size + ' paragraf düzenlendi.';
    (activeEntry.contentEdits ??= []).push({kind: 'typography', blob, summary});
    setWorkingCopyReport(data);
    applied = true;
    status(summary, false, true);
  });
  if (applied) $('undo-typography').focus();
}

function undoTypography() {
  if (busy || activeEntry?.contentEdits?.at(-1)?.kind !== 'typography') return;
  activeEntry.contentEdits.pop();
  setWorkingCopyReport(null);
  $('scan-typography').focus();
  status('Son tipografi düzenlemesi geri alındı.', false, true);
}

function installTypography() {
  $('scan-typography').addEventListener('click', scanTypography);
  $('apply-typography').addEventListener('click', applyTypography);
  $('undo-typography').addEventListener('click', undoTypography);
}
