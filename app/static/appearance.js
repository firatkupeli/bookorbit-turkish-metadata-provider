'use strict';
(function(){
  const theme=document.getElementById('theme-select'),size=document.getElementById('text-size');
  function apply(){
    document.documentElement.dataset.theme=theme.value;
    document.documentElement.style.setProperty('--font-scale',size.value==='large'?'1.2':'1');
    try{localStorage.setItem('kunye-appearance',JSON.stringify({theme:theme.value,size:size.value}));}catch{}
  }
  try{
    const saved=JSON.parse(localStorage.getItem('kunye-appearance')||'{}');
    if(['light','dark'].includes(saved.theme))theme.value=saved.theme;
    if(['standard','large'].includes(saved.size))size.value=saved.size;
  }catch{}
  theme.addEventListener('change',apply);size.addEventListener('change',apply);apply();
})();
