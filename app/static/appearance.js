
'use strict';
(function(){
  const theme=document.getElementById('theme-toggle'),font=document.getElementById('font-toggle');
  let state={theme:'light',size:'standard'};
  try{const saved=JSON.parse(localStorage.getItem('kunye-appearance')||'{}');if(['light','dark'].includes(saved.theme))state.theme=saved.theme;if(['standard','large'].includes(saved.size))state.size=saved.size;}catch{}
  function apply(){
    document.documentElement.dataset.theme=state.theme;
    document.documentElement.style.setProperty('--font-scale',state.size==='large'?'1.2':'1');
    theme.setAttribute('aria-pressed',String(state.theme==='dark'));font.setAttribute('aria-pressed',String(state.size==='large'));
    theme.title=state.theme==='dark'?'Açık temaya geç':'Koyu temaya geç';theme.setAttribute('aria-label',theme.title);
    font.title=state.size==='large'?'Standart yazı boyutuna dön':'Yazıyı büyüt';font.setAttribute('aria-label',font.title);
    try{localStorage.setItem('kunye-appearance',JSON.stringify(state));}catch{}
  }
  theme.addEventListener('click',()=>{state.theme=state.theme==='light'?'dark':'light';apply();});
  font.addEventListener('click',()=>{state.size=state.size==='standard'?'large':'standard';apply();});apply();
})();
