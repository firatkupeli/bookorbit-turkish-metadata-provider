'use strict';
function renderRepairState(){
  const reports=[activeEntry?.sourceReport,prepared?.data?.report];
  const repairable=reports.some(report=>report?.issues?.some(issue=>
    ['invalid_xml','broken_anchor','broken_link'].includes(issue.code)));
  $('repair-book').disabled=!file||busy||!repairable;
  $('undo-repair').hidden=!activeEntry?.repairFile;
  $('undo-repair').disabled=busy;
  $('repair-status').textContent=activeEntry?.repairSummary||'XHTML yazım hataları ve hedefi doğrulanabilen kopuk bağlantılar çalışma kopyasında düzeltilebilir.';
  $('epubcheck-book').disabled=!file||busy;
  $('epubcheck-output-button').hidden=!prepared;
  $('epubcheck-output-button').disabled=!prepared||busy;
  $('epubcheck-output').hidden=!prepared?.epubcheck;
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
    renderReport($('source-report'),data.report);
    status('Kitabın sağlık raporu hazır.');
  });
}

function renderRepairComparison(){
  const summary=$('repair-comparison');
  const before=activeEntry?.repairBefore,after=activeEntry?.sourceReport;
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
  renderEpubCheck($('epubcheck-source'),activeEntry?.epubcheck,'Çalışma kopyası');
  $('epubcheck-status').textContent='';
}

async function checkWithEpubCheck(output){
  if(!file||busy||(output&&!prepared))return;
  await action('EPUBCheck çalışıyor…',async()=>{
    const statusLine=$('epubcheck-status');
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
    const before=activeEntry.repairBefore||activeEntry.sourceReport||
      (await epubReport(workingFile(),file.name)).report;
    const form=new FormData();form.append('file',workingFile(),file.name);
    const response=await api('/web/epub/repair',{method:'POST',body:form});
    const candidate=await response.blob(),count=Number(response.headers.get('X-Repair-Files')),edits=Number(response.headers.get('X-Repair-Edits'));
    if(!Number.isSafeInteger(count)||count<1||!Number.isSafeInteger(edits)||edits<1)throw new Error('Onarım sonucu doğrulanamadı. Mevcut dosyan değiştirilmedi.');
    const data=await epubReport(candidate,file.name);
    activeEntry.repairFile=candidate;
    activeEntry.repairBefore=before;
    activeEntry.sourceReport=data.report;
    activeEntry.epubcheck=null;
    activeEntry.repairSummary=count+' dosyada '+edits+' düzeltme uygulandı. Kalan hata sayısı '+data.report.errors+'.';
    invalidate();
    const blocked=blocksBatchExport(data.report);
    if(blocked){activeEntry.stage='error';activeEntry.message='Onarım denendi · '+data.report.errors+' hata kaldı';}
    renderReport($('source-report'),data.report);renderSourceHealth();renderState();
    status(activeEntry.repairSummary+(blocked?' İstersen bu kitabı atlayıp devam et.':' Şimdi Uygula ve sıradaki ile devam edebilirsin.'),blocked,true);
  });
}
function undoRepair(){
  if(!activeEntry||busy)return;
  activeEntry.repairFile=null;activeEntry.repairSummary='';activeEntry.sourceReport=null;
  activeEntry.repairBefore=null;activeEntry.epubcheck=null;
  $('source-report').replaceChildren(node('p','Yüklenen kitabı yeniden kontrol edebilirsin.','hint'));
  renderSourceHealth();
  invalidate();status('Onarım geri alındı; metaveri ve kapak seçimlerin korundu.',false,true);
}
function installRepair(){
  $('repair-book').addEventListener('click',repairBook);
  $('undo-repair').addEventListener('click',undoRepair);
  $('check-book').addEventListener('click',checkWorkingBook);
  $('epubcheck-book').addEventListener('click',()=>checkWithEpubCheck(false));
  $('epubcheck-output-button').addEventListener('click',()=>checkWithEpubCheck(true));
}
