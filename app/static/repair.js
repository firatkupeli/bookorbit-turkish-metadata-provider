'use strict';
function renderRepairState(){
  const reports=[activeEntry?.sourceReport,prepared?.data?.report];
  const hasXmlError=reports.some(report=>report?.issues?.some(issue=>issue.code==='invalid_xml'));
  $('repair-book').disabled=!file||busy||!hasXmlError;
  $('undo-repair').hidden=!activeEntry?.repairFile;
  $('undo-repair').disabled=busy;
  $('repair-status').textContent=activeEntry?.repairSummary||'Onarım isteğe bağlıdır. Basit XHTML hataları çalışma kopyasında düzeltilir; özgün dosyan korunur.';
}
async function repairBook(){
  if(!file||busy)return;
  await action('Basit XML düzeltmeleri deneniyor…',async()=>{
    const form=new FormData();form.append('file',workingFile(),file.name);
    const response=await api('/web/epub/repair',{method:'POST',body:form});
    const candidate=await response.blob(),count=Number(response.headers.get('X-Repair-Files')),edits=Number(response.headers.get('X-Repair-Edits'));
    if(!Number.isSafeInteger(count)||count<1||!Number.isSafeInteger(edits)||edits<1)throw new Error('Onarım sonucu doğrulanamadı. Mevcut dosyan değiştirilmedi.');
    const check=new FormData();check.append('file',candidate,file.name);
    const data=await(await api('/web/epub/check',{method:'POST',body:check})).json();
    activeEntry.repairFile=candidate;
    activeEntry.sourceReport=data.report;
    activeEntry.repairSummary=count+' dosyada '+edits+' basit XML düzeltmesi uygulandı. Kalan hata: '+data.report.errors+'.';
    invalidate();
    if(data.report.errors){activeEntry.stage='error';activeEntry.message='Onarım denendi · '+data.report.errors+' hata kaldı';}
    renderReport($('source-report'),data.report);renderState();
    status(data.report.errors?activeEntry.repairSummary+' İstersen bu kitabı atlayıp devam et.':activeEntry.repairSummary+' Şimdi Uygula ve sıradaki ile devam edebilirsin.',Boolean(data.report.errors),true);
  });
}
function undoRepair(){
  if(!activeEntry||busy)return;
  activeEntry.repairFile=null;activeEntry.repairSummary='';activeEntry.sourceReport=null;
  $('source-report').replaceChildren(node('p','Yüklenen kitabı yeniden kontrol edebilirsin.','hint'));
  invalidate();status('Onarım geri alındı; metaveri ve kapak seçimlerin korundu.',false,true);
}
function installRepair(){
  $('repair-book').addEventListener('click',repairBook);
  $('undo-repair').addEventListener('click',undoRepair);
}
