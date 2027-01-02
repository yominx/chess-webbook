
(()=>{
const $=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LINES=JSON.parse(document.getElementById('lines').textContent);
const OUTLINE=JSON.parse(document.getElementById('outline').textContent);
const CHAPTERS=JSON.parse(document.getElementById('chapters').textContent);
const META=JSON.parse(document.getElementById('bookmeta').textContent);
const NP=META.np,root=document.documentElement,PK=META.key+'-page';
const FILES=META.files||[{f:'',k:CHAPTERS0(),p0:1,p1:META.np}],ME=META.me||0,NCH=JSON.parse(document.getElementById('chapters').textContent).length;
function CHAPTERS0(){return JSON.parse(document.getElementById('chapters').textContent).map((c,k)=>k)}
function fileOfCh(k){return FILES.find(F=>F.k.includes(k))}
function fileOfPage(n){let t=FILES[0];for(const F of FILES)if(F.p0<=n)t=F;return t}
function away(F,hash){if(!F||F===FILES[ME])return false;navigating=false;location.href=F.f+(hash?'#'+hash:'');return true}
let cur=null,flip=false,srcEl=null;
const store={get(k){try{return localStorage.getItem(k)}catch(e){return null}},set(k,v){try{localStorage.setItem(k,v)}catch(e){}}};

// ---------- reading prefs ----------
const mobile=matchMedia('(max-width:767px), (max-width:959px) and (pointer:coarse)');
const fontKey=()=>mobile.matches?'wb-fs-mobile':'wb-fs-desktop';
const MIN_FONT=8,MAX_FONT=40;
const clampFont=value=>Math.max(MIN_FONT,Math.min(MAX_FONT,value));
function readingSize(){
 const saved=Number(store.get(fontKey())||store.get('wb-fs'));
 return clampFont(saved||(mobile.matches?12:18));
}
let fs=readingSize(),wide=store.get('wb-wide')=='1',textPref=store.get('wb-text')=='1';
function applyPrefs(){root.style.setProperty('--fs',fs+'px');document.body.classList.toggle('wide',wide);$('#fsv').textContent=fs;
 $('#fsm').disabled=fs<=MIN_FONT;$('#fsp').disabled=fs>=MAX_FONT;
 document.querySelectorAll('#segw button').forEach(b=>b.setAttribute('aria-pressed',(b.dataset.v=='w')==wide));
 $('#txt').checked=textPref}

// ---------- chess ----------
function parseFen(f){const b={};const r=f.split(' ')[0].split('/');for(let y=0;y<8;y++){let x=0;for(const c of r[y]){if(/\d/.test(c))x+=+c;else{b['abcdefgh'[x]+(8-y)]=c;x++}}}return b}
function apply(b,u){if(u=='0000')return b;b={...b};const f=u.slice(0,2),t=u.slice(2,4),p=b[f];delete b[f];
 if(p&&/[pP]/.test(p)&&f[0]!=t[0]&&!b[t]){delete b[t[0]+f[1]]}
 if(p&&/[kK]/.test(p)&&Math.abs(f.charCodeAt(0)-t.charCodeAt(0))==2){const r=t[1];if(t[0]=='g'){b['f'+r]=b['h'+r];delete b['h'+r]}else{b['d'+r]=b['a'+r];delete b['a'+r]}}
 b[t]=u.length>4?(p==p.toUpperCase()?u[4].toUpperCase():u[4]):p;return b}
const SYM={K:'pK',Q:'pQ',R:'pR',B:'pB',N:'pN',P:'pP',k:'pk',q:'pq',r:'pr',b:'pb',n:'pn',p:'pp'};
function svg(b,last,fl,coords,lab,draw){let s='<svg viewBox="0 0 360 360" xmlns="http://www.w3.org/2000/svg" role="img">';
 for(let y=0;y<8;y++)for(let x=0;x<8;x++){const fx=fl?7-x:x,fy=fl?7-y:y,sq='abcdefgh'[fx]+(8-fy);const dark=(x+y)%2==1;
  const hl=last&&(last.slice(0,2)==sq||last.slice(2,4)==sq);
  s+=`<rect x="${x*45}" y="${y*45}" width="45" height="45" fill="${hl?(dark?'var(--hlD)':'var(--hlL)'):(dark?'var(--dk)':'var(--lt)')}"/>`;
  if(b[sq])s+=`<use href="#${SYM[b[sq]]}" x="${x*45}" y="${y*45}" width="45" height="45"/>`;
  if(lab&&lab[sq])s+=`<text x="${x*45+22.5}" y="${y*45+31}" text-anchor="middle" font-size="24" font-weight="700" fill="#191d1c" font-family="sans-serif">${esc(lab[sq])}</text>`;
  if(coords){if(x==0)s+=`<text x="2.5" y="${y*45+11}" font-size="9.5" fill="${dark?'var(--lt)':'#565c68'}" font-family="sans-serif">${8-fy}</text>`;
   if(y==7)s+=`<text x="${x*45+37.5}" y="356.5" font-size="9.5" fill="${dark?'var(--lt)':'#565c68'}" font-family="sans-serif">${'abcdefgh'[fx]}</text>`}}
// marks drawn on otherwise empty teaching diagrams (도해 1 경계선, 도해 2 중앙): line / box / dot
 if(draw&&draw.includes('line'))s+='<line x1="0" y1="180" x2="360" y2="180" stroke="#191d1c" stroke-width="4"/>';
 if(draw&&draw.includes('box'))s+='<rect x="135" y="135" width="90" height="90" fill="none" stroke="#191d1c" stroke-width="4"/>';
 if(draw&&draw.includes('dot'))s+='<circle cx="180" cy="180" r="7" fill="#191d1c"/>';
 if(draw)s+=marks(draw,fl);
 return s+'</svg>'}
// general marks, square to square: l-a1-h8 line, a-d4-h8 arrow, r-c3-f6 outline, h-c3-f6 hatching, o-d4-2 circle (radius in squares)
function marks(draw,fl){const P=q=>{const x='abcdefgh'.indexOf(q[0]),y=8-q[1];return[(fl?7-x:x)*45+22.5,(fl?7-y:y)*45+22.5]};let s='';
 for(const d of draw){const [k,a,b]=d.split('-');if(!b)continue;const [x,y]=P(a);
  if(k=='o'){s+=`<circle cx="${x}" cy="${y}" r="${b*45}" fill="none" stroke="#191d1c" stroke-width="2.5"/>`;continue}
  const [u,v]=P(b);
  if(k=='l'||k=='a')s+=`<line x1="${x}" y1="${y}" x2="${u}" y2="${v}" stroke="#191d1c" stroke-width="2.5"/>`;
  if(k=='a'){const w=Math.atan2(v-y,u-x);s+=`<path d="M${[0,.42,-.42].map(e=>e?`${(u-13*Math.cos(w+e)).toFixed(1)} ${(v-13*Math.sin(w+e)).toFixed(1)}`:`${u} ${v}`).join('L')}Z" fill="#191d1c"/>`}
  if(k=='r'||k=='h'){const X=Math.min(x,u)-22.5,Y=Math.min(y,v)-22.5,W=Math.abs(x-u)+45,H=Math.abs(y-v)+45;
   if(k=='h'){let p='';for(let i=9;i<W;i+=9)p+=`M${X+i} ${Y}v${H}`;for(let i=9;i<H;i+=9)p+=`M${X} ${Y+i}h${W}`;s+=`<path d="${p}" stroke="#191d1c" stroke-width=".8" opacity=".55" fill="none"/>`}
   else s+=`<rect x="${X}" y="${Y}" width="${W}" height="${H}" fill="none" stroke="#191d1c" stroke-width="2.5"/>`}}
 return s}
// Same position as a text grid: uppercase = white, lowercase = black.
function tboard(b,last,fl,coords,lab,draw){let s='<div class="tb" role="img" aria-label="텍스트 체스판">';
 for(let y=0;y<8;y++)for(let x=0;x<8;x++){const fx=fl?7-x:x,fy=fl?7-y:y,sq='abcdefgh'[fx]+(8-fy);
  const hl=last&&(last.slice(0,2)==sq||last.slice(2,4)==sq);const p=b[sq],l=lab&&lab[sq];
  const cls=[hl?'h':'',p&&p==p.toLowerCase()?'b':'',l&&!p?'lab':'',draw&&draw.includes('line')&&fy==3?'ln':'',draw&&draw.includes('dot')&&sq=='d4'?'dt':''].filter(Boolean).join(' ');
  // one outline around d4-e5: inset edges on the outer sides of the four squares
  let st='';if(draw&&draw.includes('box')&&'de'.includes(sq[0])&&'45'.includes(sq[1])){const e=[];if(sq[1]=='5')e.push('inset 0 3px 0 #f3e3a0');if(sq[1]=='4')e.push('inset 0 -3px 0 #f3e3a0');if(sq[0]=='d')e.push('inset 3px 0 0 #f3e3a0');if(sq[0]=='e')e.push('inset -3px 0 0 #f3e3a0');st=` style="box-shadow:${e.join(',')}"`}
  let c=l&&!p?esc(l):(p||'');
  if(coords){if(x==0)c+=`<i class="r">${8-fy}</i>`;if(y==7)c+=`<i class="f">${'abcdefgh'[fx]}</i>`}
  s+=`<span${cls?` class="${cls}"`:''}${st}>${c}</span>`}
 return s+'</div>'}
const boardHtml=(...a)=>textPref?tboard(...a):svg(...a);
function pos(L,i){if(!L.p)L.p=[parseFen(L.f)];while(L.p.length<=i)L.p.push(apply(L.p[L.p.length-1],L.m[L.p.length-1]));return L.p[i]}
function numFor(L,k){const ply=L.n+k,mn=Math.floor(ply/2)+1;return ply%2?mn+'...':mn+'.'}

// ---------- page of any element: the last page marker before it ----------
let markers;
function pageOf(el){if(!el)return null;let lo=0,hi=markers.length-1,ans=null;
 while(lo<=hi){const mid=(lo+hi)>>1,m=markers[mid];
  if(m===el||m.compareDocumentPosition(el)&Node.DOCUMENT_POSITION_FOLLOWING){ans=+m.dataset.p;lo=mid+1}else hi=mid-1}
 return ans}

// ---------- board popup ----------
const HB=52;
let cw=+store.get('wb-cw')||0;
function defaultCw(){return Math.round(Math.max(220,Math.min(320,innerHeight*.34)))}
function fitCw(){// keep the whole card on screen: board + ~230px of header, buttons and move list
 const maxW=Math.min(innerWidth,Math.max(220,innerHeight-HB-230+24));
 const w=Math.max(200,Math.min(cw||defaultCw(),maxW,640));
 root.style.setProperty('--cw',w+'px');document.body.classList.toggle('small-card',w<250);return w}
function showBoard(li,i,el){const L=LINES[li];if(!L)return;i=Math.max(0,Math.min(i,L.m.length));cur={li,i};if(el)srcEl=el;
 fitCw();
 $('#board').innerHTML=boardHtml(pos(L,i),i?L.m[i-1]:null,flip,true);
 $('#pmove').firstChild.textContent=i?numFor(L,i-1)+L.s[i-1]:'시작 국면';
 const t=$('#pturn');const w=(L.n+i)%2==0;t.textContent=w?'백 차례':'흑 차례';t.className=w?'':'b';
 $('#psub').textContent=L.t||'';
 $('#b0').disabled=$('#b1').disabled=i==0;$('#b2').disabled=$('#b3').disabled=i==L.m.length;
 $('#up').classList.toggle('show',L.u!=null);
 const exampleNote='＊는 원서에서 생략한 응수의 한 예입니다.';
 let h='<span class="lab">수순</span>';for(let k=0;k<L.m.length;k++){const ply=L.n+k;if(ply%2==0||k==0)h+=` <i>${numFor(L,k)}</i>`;
  const example=L.examples?.includes(k),ins=L.x?.includes(k);
  const hint=example?exampleNote:ins?'본문에 적히지 않았지만 앞뒤 수순에 맞는 수가 이것뿐이라 넣었어요':L.m[k]=='0000'?'본문이 이 수를 건너뛰고 다음 수로 넘어가요':'';
  h+=`<b data-k="${k+1}" class="${k+1==i?'on':''}${ins?' ins':''}"${hint?' title="'+hint+'"':''}>${esc(L.s[k])}${example?'＊':''}</b> `}
 $('#list').innerHTML=L.m.length?h:'<span class="note">이 국면에서 이어지는 수가 본문에 없어요.</span>';
 const on=$('#list b.on');if(on)on.scrollIntoView({block:'nearest'});
 document.querySelectorAll('.mv.on').forEach(e=>e.classList.remove('on'));
 const m=document.querySelector(`.mv[data-l="${li}"][data-i="${i}"]`)||null;if(m)m.classList.add('on');
 const anchor=m||srcEl;const pg=pageOf(anchor);
 $('#back').disabled=!anchor;$('#backp').textContent=pg?`본문 ${pg}쪽`:'';
 const fx=$('#fxn');
 fx.textContent=m?.dataset.fx?`본문의 ${m.textContent}는 이 국면에서 둘 수 없어서 ${m.dataset.fx}로 읽었어요.`:L.examples?.length?exampleNote:'';
 fx.classList.toggle('show',!!fx.textContent);
 $('#pop').classList.add('open')}
function closePop(){$('#pop').classList.remove('open');document.querySelectorAll('.mv.on').forEach(e=>e.classList.remove('on'))}
function resizeCard(w){cw=Math.round(w);store.set('wb-cw',cw);if(cur)showBoard(cur.li,cur.i);else fitCw()}
$('#list').addEventListener('click',e=>{const k=e.target.dataset.k;if(k)showBoard(cur.li,+k)});
$('#b0').onclick=()=>showBoard(cur.li,0);$('#b1').onclick=()=>showBoard(cur.li,cur.i-1);$('#b2').onclick=()=>showBoard(cur.li,cur.i+1);$('#b3').onclick=()=>showBoard(cur.li,1e9);
$('#back').onclick=()=>{const m=document.querySelector('.mv.on')||srcEl;if(m)reveal(m)};
$('#up').onclick=()=>{const L=LINES[cur.li];if(L.u!=null)showBoard(L.u[0],L.u[1])};
$('#flip').onclick=()=>{flip=!flip;showBoard(cur.li,cur.i)};
$('#zm').onclick=()=>resizeCard(fitCw()-40);$('#zp').onclick=()=>resizeCard(fitCw()+40);
$('#x').onclick=closePop;
// The board and title move the popup. Only the corner grip changes its size.
(()=>{
 const pop=$('#pop'),card=$('#card'),grip=$('#grip');
 let drag=null;
 function position(x,y){
  pop.style.setProperty('--px',x+'px');
  pop.style.setProperty('--py',y+'px');
  pop.classList.add('floating');
 }
 card.addEventListener('pointerdown',e=>{
  if(drag||!e.isPrimary||e.button!==0||!e.target.closest('#grip,#ptitle,#board'))return;
  e.preventDefault();
  const rect=card.getBoundingClientRect();
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,rect,resize:e.target===grip};
  card.setPointerCapture(e.pointerId);
  if(!drag.resize)card.classList.add('dragging');
 });
 card.addEventListener('pointermove',e=>{
  if(drag?.id!==e.pointerId)return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y,r=drag.rect;
  if(!drag.resize){
   position(r.left+dx,r.top+dy);
   return;
  }
  // A centered popup grows on both sides. A floating one keeps its opposite corner.
  const floating=pop.classList.contains('floating');
  const horizontal=-dx*(floating||innerWidth>=960?1:2);
  cw=Math.round(r.width+(Math.abs(horizontal)>Math.abs(dy)?horizontal:-dy));
  cw=fitCw();
  if(floating)position(r.right-card.offsetWidth,r.bottom-card.offsetHeight);
 });
 card.addEventListener('lostpointercapture',e=>{
  if(drag?.id!==e.pointerId)return;
  const resize=drag.resize;
  drag=null;
  card.classList.remove('dragging');
  if(resize)resizeCard(cw);
 });
})();

// ---------- chapters ----------
const chs={};document.querySelectorAll('.ch').forEach(c=>chs[+c.dataset.k]=c);
let ci=-1,page=0;
// 원문이 있는 장만 전환한다. 쪽과 도해 ID가 문서에 한 번만 나타나도록 본문을 교체한다.
const editions=JSON.parse($('#editions').textContent);
const language=$('#language'),langKey=META.key+'-language';
// 위치 권한이나 외부 요청 없이 기기의 언어·지역과 시간대로 첫 표시 언어를 추정한다.
function defaultLanguage(){
 try{
  const locale=new Intl.Locale(navigator.language);
  if(locale.language==='ko'||locale.region==='KR')return 'ko';
  if(Intl.DateTimeFormat().resolvedOptions().timeZone==='Asia/Seoul')return 'ko'
 }catch{
  if(/^ko(?:-|$)/i.test(navigator.language))return 'ko'
 }
 return 'en'
}
let preferred=store.get(langKey)||defaultLanguage();
const languages=$('#languages'),options=[...languages.children];
function highlightLanguage(option){
 for(const o of options)o.classList.toggle('active',o===option);
 if(option)language.setAttribute('aria-activedescendant',option.id);
 else language.removeAttribute('aria-activedescendant')
}
function toggleLanguages(open){
 languages.hidden=!open;
 language.setAttribute('aria-expanded',String(open));
 highlightLanguage(open?languages.querySelector('[aria-selected=true]'):null)
}
language.onclick=()=>toggleLanguages(languages.hidden);
document.addEventListener('click',e=>{if(!e.target.closest('.language'))toggleLanguages(false)});
document.addEventListener('focusin',e=>{if(!e.target.closest('.language'))toggleLanguages(false)});
languages.onmousedown=e=>e.preventDefault();
languages.onclick=e=>chooseLanguage(e.target.closest('[role=option]'));
language.onkeydown=e=>{
 if(e.key==='Tab'){toggleLanguages(false);return}
 if(!['ArrowDown','ArrowUp','Home','End','Escape','Enter',' '].includes(e.key))return;
 e.preventDefault();
 if(e.key==='Escape'){toggleLanguages(false);return}
 if(languages.hidden){toggleLanguages(true);return}
 const active=languages.querySelector('.active');
 if(e.key==='Enter'||e.key===' '){chooseLanguage(active);return}
 const available=options.filter(o=>o.getAttribute('aria-disabled')==='false');
 const i=available.indexOf(active),n=available.length;
 const next=e.key==='Home'?0:e.key==='End'?n-1:(i+(e.key==='ArrowDown'?1:n-1))%n;
 highlightLanguage(available[next])
};
function languageFor(k){
 const edition=editions[k];
 if(!edition)return 'ko';
 if(preferred==='original')return 'original';
 if(!edition.translated||preferred==='en'&&META.sourceLanguage==='en')return 'en';
 return 'ko'
}
function updateLanguage(k){
 const edition=editions[k];
 const translated=!edition||edition.translated&&(META.translatedThrough==null||page<=META.translatedThrough);
 const enabled=[!!edition,!!edition&&META.sourceLanguage==='en',translated];
 language.value=!translated&&preferred!=='original'?'en':languageFor(k);
 options.forEach((o,i)=>{
  o.setAttribute('aria-disabled',String(!enabled[i]));
  o.setAttribute('aria-selected',String(o.dataset.value===language.value))
 });
 const selected=languages.querySelector('[aria-selected=true]');
 language.querySelector('use').setAttribute('href','#icon-'+language.value);
 language.querySelector('span').textContent=selected.textContent;
 language.setAttribute('aria-label','본문 언어, '+selected.textContent);
 if(!languages.hidden)highlightLanguage(selected);
 language.title=!translated?'한국어 번역 준비 중 · 영어 원문 표시':'본문 언어';
 const title=language.value==='ko'?CHAPTERS[k].t:edition.title;
 $('#chtitle').textContent=title;document.title=title+' — '+META.title
}
function applyLanguage(){
 for(const [k,edition] of Object.entries(editions)){
  const ch=chs[k],useSource=languageFor(k)!=='ko'&&edition.translated;
  ch.lang=languageFor(k)==='ko'?'ko':META.sourceLanguage;
  if(useSource===!!edition.active)continue;
  const footer=ch.querySelector(':scope > .src'),nav=ch.querySelector(':scope > .chnav');
  if(useSource){
   edition.saved=document.createDocumentFragment();
   while(ch.firstChild&&ch.firstChild!==footer)edition.saved.append(ch.firstChild);
   footer.insertAdjacentHTML('beforebegin',edition.html);
  }else{
   ch.replaceChildren(edition.saved,footer,nav);
   edition.saved=null
  }
  edition.active=useSource
 }
 markers=[...document.querySelectorAll('.pg')]
}
function chooseLanguage(option){
 if(!option||option.getAttribute('aria-disabled')==='true')return;
 toggleLanguages(false);language.focus({preventScroll:true});
 store.set(langKey,option.dataset.value);
 if(preferred===option.dataset.value)return;
 preferred=option.dataset.value;
 const ch=chs[ci],pos=page;
 const near=Array.from(ch.querySelectorAll('figure.dg')).find(f=>{
  const r=f.getBoundingClientRect();return r.top>=HB&&r.top<innerHeight/2
 });
 closePop();
 applyLanguage();updateLanguage(ci);drawFigs(ch);otherFiles.clear();scheduleSearch();
 const m=near&&document.getElementById(near.id)||ch.querySelector('#p'+pos);
 if(m)(m.closest('.pgb')||m).scrollIntoView({block:'start'});
 else scrollTo(0,0)
}

function drawFig(f){const lab={};(f.dataset.x||'').split(',').forEach(p=>{const [q,v]=p.split(':');if(v)lab[q]=v});
 let bd=f.querySelector(':scope>.bd');if(!bd){bd=document.createElement('div');f.prepend(bd)}
 bd.className='bd';bd.innerHTML=boardHtml(parseFen(f.dataset.f),null,false,true,lab,(f.dataset.draw||'').split(','));f.dataset.mode=textPref?'t':'s'}
function drawFigs(ch){const mode=textPref?'t':'s';ch.querySelectorAll('figure.dg').forEach(f=>{if(f.dataset.mode!=mode)drawFig(f)})}
document.querySelectorAll('figure.dg').forEach(f=>{const ph=document.createElement('div');ph.className='bd ph';f.prepend(ph)});
function chNav(k){const nav=chs[k].querySelector('.chnav');if(nav.dataset.done)return;nav.dataset.done=1;
 const b=(j,cls,lab)=>j<0||j>=NCH?'':`<button class="${cls}" data-go="${j}"><small>${lab}</small><b>${esc(CHAPTERS[j].t)}</b></button>`;
 nav.innerHTML=b(k-1,'pv','◀ 이전 장')+b(k+1,'nx','다음 장 ▶')}
function showCh(k,top){k=Math.max(0,Math.min(NCH-1,k));if(!chs[k]){away(fileOfCh(k),'ch'+k);return}if(k!=ci){
 Object.entries(chs).forEach(([j,c])=>c.classList.toggle('on',+j==k));ci=k;drawFigs(chs[k]);chNav(k);
 updateLanguage(k);
 $('#prev').disabled=k==0;$('#next').disabled=k==NCH-1}
 if(top){scrollTo(0,0);setPage(CHAPTERS[k].p)}}
function setPage(p){if(!p||p==page)return;page=p;if(META.translatedThrough!=null&&ci>=0)updateLanguage(ci);$('#pgn').textContent=p;recordPosition();markSection()}
function trackPage(){const ch=chs[ci];if(!ch)return;let p=+ch.dataset.p0;
 for(const m of ch.querySelectorAll('.pg')){if(m.getBoundingClientRect().top<HB+80)p=+m.dataset.p;else break}
 if(innerHeight+scrollY>=document.documentElement.scrollHeight-4){const all=ch.querySelectorAll('.pg');if(all.length)p=+all[all.length-1].dataset.p}
 setPage(p)}
let sq=false;addEventListener('scroll',()=>{if(sq)return;sq=true;requestAnimationFrame(()=>{sq=false;trackPage();markSection()})},{passive:true});
function flash(el){el.classList.remove('flash');void el.offsetWidth;el.classList.add('flash')}
function go(id,center){
 const hit=/^hit-(\d+)-(\d+)$/.exec(id);
 if(hit&&away(fileOfCh(+hit[1]),id))return true;
 let el=hit&&chs[hit[1]]?blocks(chs[hit[1]])[+hit[2]]:document.getElementById(id);
 if(!el){const mp=/^p(\d+)$/.exec(id),mc=/^ch(\d+)$/.exec(id);
  if(mp){const n=+mp[1],F=fileOfPage(n);if(away(F,id))return true;let t=null;for(const m of markers){if(+m.dataset.p<=n)t=m}el=t}
  else if(mc){if(away(fileOfCh(+mc[1]),id))return true}
  else{const x=(META.xref||{})[id];if(x!=null&&away(FILES[x],id))return true;const o=OUTLINE.find(o=>o.h==id);if(o&&o.f!=null&&away(FILES[o.f],id))return true;if(o&&preferred!=='ko'){
   const entry=Object.entries(editions).find(([,e])=>e.saved?.getElementById(id));
   if(entry){const ch=chs[entry[0]];return go(ch.querySelector('#p'+o.p)?'p'+o.p:ch.id,center)}
  }}}
 if(!el)return false;if(/^ch\d+$/.test(id)&&el.classList.contains('ch')){showCh(+id.slice(2),true);return true}
 const ch=el.closest('.ch');if(!ch)return false;
 showCh(+ch.dataset.k,false);
 if(/^p\d+$/.test(id)&&el.classList.contains('pg')){(el.closest('.pgb')||el).scrollIntoView({block:'start'});setPage(+id.slice(1))}
 else{el.scrollIntoView({block:center&&!hit?'center':'start'});flash(el);trackPage()}
 return true}
function reveal(el){const ch=el.closest('.ch');if(ch)showCh(+ch.dataset.k,false);el.scrollIntoView({block:'center'});flash(el)}

// ---------- input ----------
$('#prev').onclick=()=>navigate('ch'+(ci-1));$('#next').onclick=()=>navigate('ch'+(ci+1));
$('#book').addEventListener('click',e=>{
 const nb=e.target.closest('.chnav button');if(nb){navigate('ch'+nb.dataset.go);return}
 const mv=e.target.closest('.mv:not(.bad)');if(mv){e.preventDefault();showBoard(+mv.dataset.l,+mv.dataset.i,mv);return}
 const a=e.target.closest('a[href^="#"]');if(a){e.preventDefault();navigate(a.getAttribute('href').slice(1),true);return}
 const f=e.target.closest('figure.dg[data-l]');if(f){showBoard(+f.dataset.l,+f.dataset.i,f);return}});
document.addEventListener('keydown',e=>{
 if(e.target.matches('input,select,#language')||e.altKey||e.ctrlKey||e.metaKey)return;
 if($('#pop').classList.contains('open')){if(e.key=='ArrowRight'){showBoard(cur.li,cur.i+1);e.preventDefault();return}if(e.key=='ArrowLeft'){showBoard(cur.li,cur.i-1);e.preventDefault();return}if(e.key=='Escape'){closePop();return}}
 if(e.key=='Escape'){if(!pinned())closeToc();$('#jump').classList.remove('on');$('#prefs').classList.remove('on');return}
 if(e.key=='ArrowRight'&&ci<NCH-1){navigate('ch'+(ci+1));e.preventDefault()}
 else if(e.key=='ArrowLeft'&&ci>0){navigate('ch'+(ci-1));e.preventDefault()}});
// jump
$('#pgbtn').onclick=()=>{$('#prefs').classList.remove('on');const j=$('#jump');j.classList.toggle('on');if(j.classList.contains('on')){const i=$('#jin');i.value=page;i.select();i.focus()}};
$('#jgo').onclick=()=>{const n=Math.max(1,Math.min(NP,+$('#jin').value|0));navigate('p'+n);$('#jump').classList.remove('on')};
$('#jin').addEventListener('keydown',e=>{if(e.key=='Enter')$('#jgo').onclick();if(e.key=='Escape')$('#jump').classList.remove('on')});
// prefs
$('#prefbtn').onclick=()=>{$('#prefs').classList.toggle('on');$('#jump').classList.remove('on')};
function keepSpot(fn){const m=markers.find(x=>x.dataset.p==page);fn();if(m)(m.closest('.pgb')||m).scrollIntoView({block:'start'})}
function changeFont(step){keepSpot(()=>{
 fs=clampFont(fs+step);store.set(fontKey(),fs);applyPrefs()
})}
$('#fsm').onclick=()=>changeFont(-1);
$('#fsp').onclick=()=>changeFont(1);
mobile.addEventListener('change',()=>{fs=readingSize();applyPrefs()});
$('#segw').onclick=e=>{const b=e.target.closest('button');if(!b)return;keepSpot(()=>{wide=b.dataset.v=='w';store.set('wb-wide',wide?'1':'0');applyPrefs()})};
$('#txt').onchange=()=>{textPref=$('#txt').checked;store.set('wb-text',textPref?'1':'0');redrawBoards()};
document.addEventListener('click',e=>{if(!e.target.closest('#prefs,#prefbtn'))$('#prefs').classList.remove('on');if(!e.target.closest('#jump,#pgbtn'))$('#jump').classList.remove('on')});
addEventListener('resize',()=>{if($('#pop').classList.contains('open'))showBoard(cur.li,cur.i)});
function redrawBoards(){applyPrefs();if(chs[ci])drawFigs(chs[ci]);if(cur&&$('#pop').classList.contains('open'))showBoard(cur.li,cur.i)}
// 목차와 검색 결과는 같은 패널을 사용한다.
const toc=$('#toc'),tl=$('#toc ol'),query=$('#find'),results=$('#hits');
const desktop=matchMedia('(min-width:1080px)');
const pinned=()=>document.body.classList.contains('pinned');
// 장보다 위 단계(부)는 구분 제목, 장은 항상 보이고, 소제목은 읽고 있는 장에서만 펼친다.
const CHAPTER=META.tocLevel||0,links=[];
const items=[];
OUTLINE.forEach((o,k)=>{
 const a=document.createElement('a');a.href='#'+o.h;a.dataset.k=k;links.push(a);
 const before=OUTLINE[k-1];
 if(o.d){
  a.textContent=o.d;a.title='도해 '+o.d+' · '+o.t.replace(/^도해 \S+ · /,'')+' ('+o.p+'쪽)';
  if(before?.d&&before.l===o.l){items[k-1].append(a);items.push(items[k-1]);return}
 }else a.innerHTML='<span>'+esc(o.t)+'</span><i>'+o.p+'</i>';
 const li=document.createElement('li'),parent=OUTLINE[k+1]?.l>o.l,part=parent&&OUTLINE[k+1].l<=CHAPTER;
 li.className=(part?'part':o.l<=CHAPTER?'chap':o.l===CHAPTER+1?'sub':'sub deep')+(o.d?' boards':'');
 if(parent&&!part){
  const b=document.createElement('button');
  b.className='fold';b.setAttribute('aria-expanded','false');
  b.setAttribute('aria-label',o.t+' 하위 목차');
  b.onclick=()=>{
   b.setAttribute('aria-expanded',String(b.getAttribute('aria-expanded')!=='true'));
   updateFolds()
  };
  li.append(b)
 }
 li.append(a);tl.append(li);items.push(li)
});
function updateFolds(){
 let hiddenBelow=Infinity;
 items.forEach((li,i)=>{
  if(li===items[i-1])return;
  const level=OUTLINE[i].l;
  li.hidden=level>hiddenBelow;
  if(!li.hidden)hiddenBelow=li.querySelector('[aria-expanded=false]')?level:Infinity
 })
}
// 현재 항목과 그 위 단계를 펼친다. 장이 바뀌면 나머지는 모두 접는다.
let openPath=[];
function openSection(k){
 if(items[k].className==='part')k++; // 부 제목에 있으면 그 첫 장을 펼친다
 const path=[k];
 for(let j=k-1,level=OUTLINE[k].l;j>=0&&level>0;j--)if(OUTLINE[j].l<level){path.unshift(j);level=OUTLINE[j].l}
 const folds=path.filter(j=>items[j].querySelector('.fold'));
 const set=(j,on)=>items[j].querySelector('.fold').setAttribute('aria-expanded',String(on));
 if(folds[0]!==openPath[0])for(const b of tl.querySelectorAll('.fold'))b.setAttribute('aria-expanded','false');
 else for(const j of openPath)if(!folds.includes(j))set(j,false);
 for(const j of folds)if(folds[0]!==openPath[0]||!openPath.includes(j))set(j,true);
 openPath=folds;updateFolds()
}
updateFolds();
let current=-1;
function markSection(center=false){
 if(!toc.classList.contains('on'))return;
 let k=0;
 OUTLINE.forEach((o,i)=>{
  if(o.p>page)return;
  const el=document.getElementById(o.h);
  if(o.p===page&&el&&el.closest('.ch')===chs[ci]&&el.getBoundingClientRect().top>HB+80)return;
  k=i
 });
 if(k===current&&!center)return;
 current=k;
 tl.querySelector('.cur')?.classList.remove('cur');
 tl.querySelector('[aria-current]')?.removeAttribute('aria-current');
 const li=items[k],a=links[k];if(!li)return;
 openSection(k);
 a.classList.add('cur');a.setAttribute('aria-current','location');
 if(center||a.offsetTop<tl.scrollTop||a.offsetTop+a.offsetHeight>tl.scrollTop+tl.clientHeight)
  tl.scrollTop=a.offsetTop-tl.clientHeight/2
}
function setPanel(open,pin=false){
 toc.classList.toggle('on',open);toc.inert=!open;
 document.body.classList.toggle('pinned',pin);
 $('#pin').setAttribute('aria-pressed',String(pin));
 $('#pin').textContent=pin?'고정 해제':'고정';
 $('#tocbtn').setAttribute('aria-expanded',String(open));
 $('#scrim').classList.toggle('on',open&&!pin);
 if(open)markSection(true)
}
function closeToc(){
 if(pinned())store.set('wb-pin','0');
 setPanel(false)
}
function syncPin(){const on=desktop.matches&&store.get('wb-pin')==='1';setPanel(on,on)}
desktop.addEventListener('change',syncPin);
$('#pin').onclick=()=>keepSpot(()=>{
 const pin=!pinned();store.set('wb-pin',pin?'1':'0');setPanel(true,pin)
});
$('#tocbtn').onclick=()=>toc.classList.contains('on')?closeToc():setPanel(true);
$('#tocx').onclick=closeToc;$('#scrim').onclick=closeToc;
tl.onclick=e=>{
 const a=e.target.closest('a');if(!a)return;e.preventDefault();
 if(!pinned())closeToc();navigate(a.hash.slice(1))
};

// 다른 분권은 검색을 시작할 때만 읽는다. 원격 문서의 스크립트는 실행하지 않는다.
const otherFiles=new Map();
async function searchVolume(file){
 if(file===FILES[ME])return {root:document,editions};
 if(!otherFiles.has(file)){
  const task=fetch(file.f).then(async response=>{
   if(!response.ok)throw Error(response.status);
   const doc=new DOMParser().parseFromString(await response.text(),'text/html');
   const sources=JSON.parse(doc.getElementById('editions').textContent);
   for(const [k,ed] of Object.entries(sources)){
    if((preferred==='original'||preferred==='en'&&META.sourceLanguage==='en')&&ed.translated)
     doc.getElementById('ch'+k).innerHTML=ed.html
   }
   return {root:doc,editions:sources}
  }).catch(error=>{otherFiles.delete(file);throw error});
  otherFiles.set(file,task)
 }
 return otherFiles.get(file)
}
function blocks(ch){
 return [...ch.children].filter(el=>!el.matches('.src,.chnav'))
}
let searchTimer,searchVersion=0;
function scheduleSearch(){
 const version=++searchVersion,q=query.value.trim().normalize().toLowerCase();
 clearTimeout(searchTimer);results.replaceChildren();tl.hidden=!!q;results.hidden=!q;
 $('#count').textContent=q?'검색 중…':'';
 if(!q){markSection(true);return}
 searchTimer=setTimeout(async()=>{
  const volumes=await Promise.allSettled(FILES.map(searchVolume));
  if(version!==searchVersion)return;
  const hits=[];
  for(const volume of volumes){
   if(volume.status!=='fulfilled')continue;
   const doc=volume.value.root;
   for(const ch of doc.querySelectorAll('.ch')){
    const k=ch.dataset.k;
    let p=+ch.dataset.p0;
    blocks(ch).forEach((el,i)=>{
     const text=el.textContent.normalize().replace(/\s+/g,' ').trim();
     const at=text.toLowerCase().indexOf(q);
     if(at>=0&&!el.matches('.pgb'))hits.push({k,i,p,text,at});
     const last=el.querySelectorAll('.pg');
     if(last.length)p=+last[last.length-1].dataset.p
    })
   }
  }
  const partial=volumes.some(v=>v.status==='rejected');
  $('#count').textContent=(hits.length?hits.length+'개 문단':'검색 결과 없음')+(partial?' · 일부 분권을 불러오지 못했습니다':'');
  let start=0;
  function appendHits(){
   for(const hit of hits.slice(start,start+50)){
    const {k,i,p,text,at}=hit,end=at+q.length;
    const a=document.createElement('a');a.href='#hit-'+k+'-'+i;
    a.innerHTML='<small>'+esc(CHAPTERS[k].t)+' · '+p+'쪽</small>'+
     (at>28?'…':'')+esc(text.slice(Math.max(0,at-28),at))+'<mark>'+esc(text.slice(at,end))+'</mark>'+
     esc(text.slice(end,end+48))+(text.length>end+48?'…':'');
    results.append(a)
   }
   start+=50;
   if(start<hits.length){
    const more=document.createElement('button');more.textContent='더 보기';
    more.onclick=()=>{more.remove();appendHits()};results.append(more)
   }
  }
  appendHits();results.scrollTop=0
 },180)
}
query.oninput=scheduleSearch;
query.onkeydown=e=>{
 if(e.key==='Escape'){e.preventDefault();query.value='';scheduleSearch()}
 if(e.key==='Enter'&&!e.isComposing)results.querySelector('a')?.click()
};
results.onclick=e=>{
 const a=e.target.closest('a');if(!a)return;e.preventDefault();
 query.blur();if(!pinned())closeToc();navigate(a.hash.slice(1))
};
document.addEventListener('keydown',e=>{
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){
  e.preventDefault();if(!pinned())setPanel(true);query.focus();query.select()
 }
});

// 명시적인 이동만 방문 기록을 추가하고, 스크롤은 현재 항목을 갱신한다.
history.scrollRestoration='manual';
let navigating=false,restoring=false;
function recordPosition(){
 if(ci<0||restoring)return;
 const state={k:ci,p:page,y:scrollY};
 const url='#p'+page;
 if(navigating){history.pushState(state,'',url);navigating=false}
 else history.replaceState(state,'',url);
 store.set(PK,page);
 store.set('wb-recent',JSON.stringify({book:FILES[0].f,p:page,total:NP,chapter:CHAPTERS[ci].t}))
}
function navigate(id,center=false){
 if(ci>=0)history.replaceState({k:ci,p:page,y:scrollY},'',location.href);
 navigating=true;
 const ok=go(id,center);
 if(ok&&navigating)recordPosition();
 navigating=false;markSection();return ok
}
function restore(state){
 restoring=true;
 showCh(state.k,false);setPage(state.p);scrollTo(0,state.y);
 restoring=false;recordPosition();markSection(true)
}
addEventListener('popstate',e=>{
 if(e.state&&chs[e.state.k])restore(e.state);
 else if(location.hash)go(location.hash.slice(1),true)
});
addEventListener('pageshow',e=>{if(e.persisted)recordPosition()});
// start
applyPrefs();applyLanguage();syncPin();
const h=location.hash.slice(1);
const first=Math.min(...FILES[ME].k);
const saved=+store.get(PK);
if(history.state&&chs[history.state.k])restore(history.state);
else if(ME===0&&!h&&saved>0&&saved<=NP&&fileOfPage(saved)!==FILES[ME]){
 location.replace(fileOfPage(saved).f+'#p'+saved)
}else{
 if(!(h&&go(h,true))&&!(!h&&saved>0&&saved<=NP&&fileOfPage(saved)===FILES[ME]&&go('p'+saved)))showCh(first,true);
 recordPosition();markSection(true)
}
window.__book={go,showCh,get page(){return page},get chapter(){return ci}};
})();

