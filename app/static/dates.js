/* Display helpers never rewrite the source timestamp. The server validates exports. */
'use strict';
(function(root){
  function parts(value){
    var match=/^(\d{4})-(\d{2})-(\d{2})(?:T.*)?$/.exec(value);
    if(match)return [Number(match[1]),Number(match[2]),Number(match[3])];
    match=/^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(value);
    return match?[Number(match[3]),Number(match[2]),Number(match[1])]:null;
  }
  function validDay(p){
    if(!p||p[0]<1||p[0]>9999||p[1]<1||p[1]>12)return false;
    var leap=p[0]%4===0&&(p[0]%100!==0||p[0]%400===0);
    return p[2]>=1&&p[2]<=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31][p[1]-1];
  }
  function pad(n,size){return String(n).padStart(size,'0');}
  function short(value){
    var p=parts(value);return validDay(p)?pad(p[2],2)+'.'+pad(p[1],2)+'.'+pad(p[0],4):value;
  }
  function calendar(value){
    var p=parts(value);return validDay(p)?pad(p[0],4)+'-'+pad(p[1],2)+'-'+pad(p[2],2):'';
  }
  function error(value){
    value=value.trim();if(!value)return '';
    var p=parts(value),ok=false;
    if(/^\d{1,2}\.\d{1,2}\.\d{4}$/.test(value)||/^\d{4}-\d{2}-\d{2}$/.test(value))ok=validDay(p);
    else if(/^\d{4}$/.test(value))ok=Number(value)>0;
    else if(/^\d{4}-\d{2}$/.test(value))ok=validDay(parts(value+'-01'));
    else {
      var m=/^\d{4}-\d{2}-\d{2}T(\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?$/.exec(value);
      ok=Boolean(m)&&validDay(p)&&Number(m[1])<24&&Number(m[2])<60&&Number(m[3]||0)<60;
    }
    return ok?'':'Geçerli bir tarih gir: örn. 27.02.2025 veya 2025-02-27. Yalnız yıl ve ISO tarih/saat de kullanılabilir.';
  }
  root.KunyeDates={short:short,calendar:calendar,error:error};
})(typeof window==='undefined'?globalThis:window);
