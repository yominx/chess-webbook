// 모든 화면이 함께 쓰는 테마. 강조색 하나와 배경색에서 나머지 색을 계산한다.
// 화면이 그려지기 전에 색을 정하도록 <head> 에서 실행한다.
(()=>{
const root=document.documentElement,system=matchMedia('(prefers-color-scheme:dark)');
const store={get(k){try{return localStorage.getItem(k)}catch(e){return null}},set(k,v){try{v==null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch(e){}}};
const PRESETS=[['블루','#2f6fed'],['인디고','#6257d9'],['그래파이트','#5a6170'],['포레스트','#2e8b57'],['청록','#214f49'],['앰버','#c27a12'],['로즈','#d0436f'],['세피아','#8b5e3c']];
const MODES=[['auto','자동'],['light','라이트'],['dark','다크']];

// ---------- 색 계산 ----------
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
const hex=c=>'#'+c.map(v=>Math.round(v).toString(16).padStart(2,'0')).join('');
const mix=(a,b,t)=>{const x=rgb(a),y=rgb(b);return hex(x.map((v,i)=>v+(y[i]-v)*t))};
const lum=h=>{const [r,g,b]=rgb(h).map(v=>(v/=255)<=.04045?v/12.92:((v+.055)/1.055)**2.4);return .2126*r+.7152*g+.0722*b};
const contrast=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
// 대비가 모자라면 글자색 쪽으로 조금씩 옮긴다.
function readable(color,grounds,ink,min){
 for(let t=0;t<1;t+=.05){const c=mix(color,ink,t);if(grounds.every(g=>contrast(c,g)>=min))return c}
 return ink
}
function palette(key,custom,dark){
 const bg=custom||mix(dark?'#141519':'#f7f7f8',key,dark?.02:.025);
 const night=contrast('#ffffff',bg)>contrast('#000000',bg);
 let ink=night?'#e8e9ed':'#1d1e23';
 if(contrast(ink,bg)<7)ink=night?'#ffffff':'#000000';
 const paper=night?mix(bg,'#ffffff',lum(bg)>.1?0:.045):mix(bg,'#ffffff',lum(bg)<.4?0:.7);
 let tint=night?.13:.08,chip=mix(paper,key,tint);
 while(tint>0&&contrast(ink,chip)<4.5)chip=mix(paper,key,tint=Math.max(0,tint-.02));
 const grounds=[bg,paper,chip];
 const acc=readable(key,grounds,ink,4.5),btn=readable(key,[paper],ink,3);
 let dk=mix(mix(key,'#8b919c',.58),'#ffffff',.3);
 while(lum(dk)<.27)dk=mix(dk,'#ffffff',.06);
 while(lum(dk)>.4)dk=mix(dk,'#000000',.05);
 return {night,vars:{bg,paper,ink,chip,acc,btn,dk,
  on:contrast('#ffffff',btn)>=4?'#ffffff':contrast('#ffffff',btn)>contrast('#111216',btn)?'#ffffff':'#111216',
  mute:readable(mix(ink,bg,.4),grounds,ink,4.5),head:readable(mix(ink,key,.3),grounds,ink,4.5),
  line:mix(bg,ink,night?.14:.11),rule:mix(paper,acc,.45),mv:acc,mvbg:chip,
  bar:paper,barink:ink,lt:mix(dk,'#ffffff',.8),hl:night?'#6b5d22':'#f6e6a0',warn:night?'#f08a6a':'#a3412a'}}
}

// "#2f6fed", "2f6fed", "#abc", "47,111,237", "rgb(47 111 237)" 을 받는다.
function parse(text){
 const s=text.trim().toLowerCase();
 let m=/^#?([0-9a-f]{3}|[0-9a-f]{6})$/.exec(s);
 if(m)return '#'+(m[1].length===3?[...m[1]].map(c=>c+c).join(''):m[1]);
 m=/^(?:rgb\s*\()?\s*(\d{1,3})(?:\s*,\s*|\s+)(\d{1,3})(?:\s*,\s*|\s+)(\d{1,3})\s*\)?$/.exec(s);
 return m&&m.slice(1).every(v=>+v<=255)?hex(m.slice(1).map(Number)):null
}

const valid=v=>/^#[0-9a-f]{6}$/.test(v||'')?v:null;
const mode=()=>{const m=store.get('wb-theme');return m==='light'||m==='dark'?m:'auto'};
const isDark=()=>mode()==='auto'?system.matches:mode()==='dark';
const key=()=>valid(store.get('wb-color'))||PRESETS[0][1];
const bgKey=()=>'wb-bg-'+(isDark()?'dark':'light'); // 배경색은 라이트와 다크를 따로 기억한다.
function apply(){
 const {night,vars}=palette(key(),valid(store.get(bgKey())),isDark());
 root.style.colorScheme=night?'dark':'light';
 for(const [k,v] of Object.entries(vars))root.style.setProperty('--'+k,v);
 document.querySelector('meta[name=theme-color]')?.setAttribute('content',vars.bar);
 sync?.()
}
let sync;
apply();
system.addEventListener('change',apply);
addEventListener('storage',e=>{if(!e.key||/^wb-(theme|color|bg-)/.test(e.key))apply()});
addEventListener('pageshow',e=>{if(e.persisted)apply()});

// ---------- 보기 설정의 색 항목 ----------
document.addEventListener('DOMContentLoaded',()=>{
 document.querySelector('meta[name=theme-color]')?.setAttribute('content',root.style.getPropertyValue('--bar'));
 const box=document.getElementById('theme-prefs');if(!box)return;
 const field=(id,label)=>`<div class="color-field"><input type="color" id="${id}-pick" aria-label="${label} 고르기"><input type="text" id="${id}" aria-label="${label} RGB 코드" aria-describedby="${id}-error" placeholder="#2f6fed 또는 47, 111, 237" spellcheck="false" autocomplete="off"></div><small class="color-error" id="${id}-error" role="alert"></small>`;
 box.innerHTML=`<div class="prow"><span>화면 모드</span><div class="seg" id="theme-mode">${MODES.map(([v,t])=>`<button type="button" data-v="${v}">${t}</button>`).join('')}</div></div>
<div class="pblock"><span>테마 색</span><div class="swatches">${PRESETS.map(([t,c])=>`<button type="button" data-c="${c}" style="--c:${c}" title="${t}" aria-label="${t}"></button>`).join('')}</div>${field('theme-color','테마 색')}</div>
<div class="pblock"><span>배경색 <em id="theme-bg-mode"></em></span>${field('theme-bg','배경색')}<small>글자색은 배경에 맞춰 자동으로 바뀝니다.</small></div>
<div class="prow"><span></span><button type="button" class="reset" id="theme-reset">색을 기본값으로</button></div>`;
 const $=id=>document.getElementById(id);
 sync=()=>{
  for(const b of $('theme-mode').children)b.setAttribute('aria-pressed',String(b.dataset.v===mode()));
  for(const b of box.querySelectorAll('.swatches button'))b.setAttribute('aria-pressed',String(b.dataset.c===key()));
  $('theme-bg-mode').textContent=isDark()?'다크 모드':'라이트 모드';
  for(const [id,value] of [['theme-color',key()],['theme-bg',root.style.getPropertyValue('--bg')]]){
   $(id+'-pick').value=value;
   if(document.activeElement!==$(id)){$(id).value=value;$(id+'-error').textContent='';$(id).removeAttribute('aria-invalid')}
  }
 };
 const save=(k,v)=>{store.set(k,v);apply()};
 $('theme-mode').onclick=e=>{const b=e.target.closest('button');if(b)save('wb-theme',b.dataset.v)};
 box.querySelector('.swatches').onclick=e=>{const b=e.target.closest('button');if(b)save('wb-color',b.dataset.c)};
 for(const [id,k] of [['theme-color',()=>'wb-color'],['theme-bg',bgKey]]){
  $(id+'-pick').oninput=e=>save(k(),e.target.value);
  const input=$(id);
  input.oninput=()=>{
   const c=parse(input.value);
   if(c){$(id+'-error').textContent='';input.removeAttribute('aria-invalid');save(k(),c)}
  };
  input.onchange=()=>{
   if(parse(input.value)){input.value=parse(input.value);return}
   $(id+'-error').textContent='#2f6fed 나 47, 111, 237 처럼 입력해 주세요.';input.setAttribute('aria-invalid','true')
  };
  input.onkeydown=e=>{e.stopPropagation();if(e.key==='Enter')input.onchange()}
 }
 $('theme-reset').onclick=()=>{for(const k of ['wb-color','wb-bg-light','wb-bg-dark'])store.set(k,null);apply()};
 sync()
});
})();
