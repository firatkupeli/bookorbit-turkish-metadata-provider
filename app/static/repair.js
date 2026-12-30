'use strict';
function renderRepairState(){
  const reports=[activeEntry?.sourceReport,prepared?.data?.report];
  const repairable=reports.some(report=>report?.issues?.some(issue=>
    issue.code==='invalid_xml'||issue.code==='broken_anchor'));
  $('repair-book').disabled=!file||busy||!repairable;
  $('undo-repair').hidden=!activeEntry?.repairFile;
  $('undo-repair').disabled=busy;
  $('repair-status').textContent=activeEntry?.repairSummary||'Basit XHTML hataları ve hedefi kitapta tek olan kopuk bağlantılar çalışma kopyasında düzeltilebilir. Özgün dosyan korunur.';
}
async function repairBook(){
  if(!file||busy)return;
  await action('Kitap onarımı deneniyor…',async()=>{
    const form=new FormData();form.append('file',workingFile(),file.name);
    const response=await api('/web/epub/repair',{method:'POST',body:form});
    const candidate=await response.blob(),count=Number(response.headers.get('X-Repair-Files')),edits=Number(response.headers.get('X-Repair-Edits'));
    if(!Number.isSafeInteger(count)||count<1||!Number.isSafeInteger(edits)||edits<1)throw new Error('Onarım sonucu doğrulanamadı. Mevcut dosyan değiştirilmedi.');
    const check=new FormData();check.append('file',candidate,file.name);
    const data=await(await api('/web/epub/check',{method:'POST',body:check})).json();
    activeEntry.repairFile=candidate;
    activeEntry.sourceReport=data.report;
    activeEntry.repairSummary=count+' dosyada '+edits+' düzeltme uygulandı. Kalan hata sayısı '+data.report.errors+'.';
    invalidate();
    const blocked=blocksBatchExport(data.report);
    if(blocked){activeEntry.stage='error';activeEntry.message='Onarım denendi · '+data.report.errors+' hata kaldı';}
    renderReport($('source-report'),data.report);renderState();
    status(activeEntry.repairSummary+(blocked?' İstersen bu kitabı atlayıp devam et.':' Şimdi Uygula ve sıradaki ile devam edebilirsin.'),blocked,true);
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
