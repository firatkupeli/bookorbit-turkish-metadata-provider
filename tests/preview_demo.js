// Served only by the loopback fixture app, never main:app.
async function loadDemo(){
  const response=await fetch('/preview/sample.epub');
  const book=new File([await response.blob()],'Kunye-deneme.epub',{type:'application/epub+zip'});
  await loadFile(book);
}
async function loadDemoBatch(){
  const files=[];
  for(const [name,kind] of [['Deneme-1.epub','exact'],['Deneme-2.epub','exact'],['Baski-kontrol.epub','review'],['Elle-duzenle.epub','missing']]){
    const response=await fetch('/preview/sample.epub?kind='+kind);
    files.push(new File([await response.blob()],name,{type:'application/epub+zip'}));
  }
  await addBooks(files);
}
document.getElementById('demo-load').addEventListener('click',loadDemo);
document.getElementById('demo-batch').addEventListener('click',loadDemoBatch);
document.getElementById('demo-typography').addEventListener('click',async()=>{
  const response=await fetch('/preview/sample.epub?kind=typography');
  await addBooks([new File([await response.blob()],'Turkce-tipografi.epub',{type:'application/epub+zip'})]);
  selectEditorView('health');
});
document.getElementById('demo-edition').addEventListener('click',async()=>{
  const response=await fetch('/preview/sample.epub?kind=edition');
  await addBooks([new File([await response.blob()],'Farkli-baski.epub',{type:'application/epub+zip'})]);
  selectEditorView('edit');
});
document.getElementById('demo-repair').addEventListener('click',async()=>{
  const files=[];
  for(const [name,kind] of [['Onarim-denemesi.epub','repair'],['Onarilamayan-ornek.epub','unrepairable']]){
    const response=await fetch('/preview/sample.epub?kind='+kind);
    files.push(new File([await response.blob()],name,{type:'application/epub+zip'}));
  }
  await addBooks(files);selectEditorView('edit');
});
document.getElementById('mail-key').value='kunye-preview-local-demo-key';
document.getElementById('verification-email').value='deneme@example.invalid';
document.getElementById('code-recipient').value='deneme@kindle.com';
document.getElementById('mail-recipient').value='deneme@example.invalid';
const mailbox=document.createElement('section');
mailbox.className='preview-mailbox';mailbox.setAttribute('aria-label','Test posta kutusu');
document.getElementById('mail-code-panel').prepend(mailbox);
let shownMail='';
async function showMail(){
  const response=await fetch('/preview/outbox',{cache:'no-store'}),messages=await response.json();
  const latest=messages.filter(message=>message.kind==='code').at(-1);
  const signature=JSON.stringify(latest||null);if(shownMail===signature)return;shownMail=signature;
  mailbox.replaceChildren();const heading=document.createElement('h4');
  heading.textContent='Test posta kutusu';mailbox.append(heading);
  const hint=document.createElement('p');
  hint.textContent='Yalnız yerel önizleme · Gerçek e-posta gönderilmez.';mailbox.append(hint);
  if(latest){
    const text=document.createElement('p');text.textContent='Deneme doğrulama kodun:';
    const code=document.createElement('strong');code.id='preview-mail-code';code.textContent=latest.code;
    mailbox.append(text,code);
  }else{
    const empty=document.createElement('p');
    empty.textContent='Kod al düğmesine bastığında deneme kodu burada görünür.';mailbox.append(empty);
  }
}
showMail();setInterval(showMail,1500);
workStartup.then(hasSaved => {
  if(!hasSaved && !new URLSearchParams(location.search).has('empty'))loadDemoBatch();
});
