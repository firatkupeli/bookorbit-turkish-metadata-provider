/* ES5 + XMLHttpRequest for older e-ink browsers. No editor bundle or WASM. */
'use strict';
(function(){
  var receiver='',timer=null,qrUrl=null,generation=0;
  function el(id){return document.getElementById(id);}
  function text(id,value){el(id).textContent=value;}
  function request(method,path,callback,binary){
    var xhr=new XMLHttpRequest();xhr.open(method,path,true);xhr.setRequestHeader('X-BookOrbit-Web','1');
    if(receiver)xhr.setRequestHeader('X-Reader-Token',receiver);
    if(binary)xhr.responseType='blob';xhr.timeout=15000;
    xhr.onload=function(){var data={};if(!binary){try{data=JSON.parse(xhr.responseText);}catch(e){}}callback(xhr.status>=200&&xhr.status<300,binary?xhr.response:data,xhr.status);};
    xhr.onerror=xhr.ontimeout=function(){callback(false,{},0);};xhr.send();
  }
  function poll(turn){
    if(turn!==generation||!receiver)return;
    request('GET','/web/reader/poll',function(ok,data,status){
      if(turn!==generation)return;
      if(!ok){text('status',status===404?'Oturumun süresi doldu. Yeni kod oluştur.':'Bağlantı bekleniyor. Yeniden deneniyor…');if(status===404){receiver='';text('expiry','');text('code','------');el('qr').hidden=true;el('book').textContent='Yeni kod oluşturarak tekrar kitap alabilirsin.';return;}}
      else {
        text('expiry','Kalan süre: '+Math.ceil(data.expires_in/60)+' dakika');
        if(data.file){
          text('status','Kitabın hazır. İndirmek için aşağıdaki bağlantıya dokun.');
          var box=el('book'),existing=box.querySelector('a');if(!existing||existing.getAttribute('href')!==data.file.url){
            while(box.firstChild)box.removeChild(box.firstChild);var link=document.createElement('a');link.className='download';link.href=data.file.url;link.textContent=data.file.name+' — İndir';box.appendChild(link);
          }
        }else text('status','Eşleşmeye hazır · Kitap bekleniyor.');
      }
      timer=setTimeout(function(){poll(turn);},5000);
    });
  }
  function start(){
    clearTimeout(timer);generation+=1;var turn=generation;receiver='';text('code','······');text('status','Kod hazırlanıyor…');text('expiry','');el('book').textContent='Kitap bekleniyor.';el('qr').hidden=true;
    if(qrUrl){URL.revokeObjectURL(qrUrl);qrUrl=null;}
    request('POST','/web/reader/session',function(ok,data){
      if(turn!==generation)return;
      if(!ok){text('status','Kod oluşturulamadı. Biraz sonra Yeni kod oluştur düğmesini dene.');return;}
      receiver=data.receiver;text('code',data.code);poll(turn);
      request('GET','/web/reader/qr?origin='+encodeURIComponent(location.protocol+'//'+location.host),function(success,blob){if(turn!==generation)return;if(success&&window.URL&&URL.createObjectURL){qrUrl=URL.createObjectURL(blob);el('qr').src=qrUrl;el('qr').hidden=false;}},true);
    });
  }
  function close(callback){
    clearTimeout(timer);generation+=1;
    if(receiver)request('POST','/web/reader/close',function(ok){if(ok){receiver='';callback();}else{text('status','Oturum kapatılamadı. Yeniden dene; en geç süre dolunca dosya silinir.');}});else callback();
  }
  el('renew').onclick=function(){close(start);};
  el('close').onclick=function(){close(function(){text('code','------');text('status','Oturum kapatıldı. Dosya silindi.');text('expiry','');el('book').textContent='Yeni kod oluşturarak tekrar kitap alabilirsin.';el('qr').hidden=true;});};
  el('help-toggle').onclick=function(){var open=el('help').hidden;el('help').hidden=!open;this.setAttribute('aria-expanded',String(open));};
  start();
})();
