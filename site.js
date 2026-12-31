const DAY=864e5,ACTIVE_DAYS=30;
const COLORS={'Death Knight':'#E8475F','Demon Hunter':'#C466E8','Druid':'#FF7C0A','Evoker':'#4FB59B','Hunter':'#AAD372','Mage':'#3FC7EB','Monk':'#00FF98','Paladin':'#F48CBA','Priest':'#FFFFFF','Rogue':'#FFF468','Shaman':'#4A95F0','Warlock':'#9A9BF0','Warrior':'#C69B6D'};
const ROLES={TANK:'Tank',HEALING:'Healer',DPS:'DPS'};
const SLOTS={head:'Head',neck:'Neck',shoulder:'Shoulders',back:'Back',chest:'Chest',wrist:'Wrists',hands:'Hands',waist:'Waist',legs:'Legs',feet:'Feet',finger1:'Ring 1',finger2:'Ring 2',trinket1:'Trinket 1',trinket2:'Trinket 2',mainhand:'Main hand',offhand:'Off hand'};
const ENCHANT=['head','shoulder','chest','legs','feet','finger1','finger2','mainhand','offhand'];
const DIFFS={mythic:'Mythic',heroic:'Heroic',normal:'Normal'};
const $=s=>document.getElementById(s),D=window.ROSTER,G=window.GUILD;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const safe=u=>/^https:\/\//.test(u||'')?esc(u):'';
const plain=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/æ/g,'ae').replace(/ø/g,'o').replace(/ð/g,'d');
const ago=t=>{const h=(Date.now()-new Date(t))/36e5;return h<1?'less than an hour ago':h<24?Math.floor(h)+(h<2?' hour ago':' hours ago'):h<48?'yesterday':Math.floor(h/24)+' days ago'};
const day=(t,o={day:'numeric',month:'long',year:'numeric'})=>new Date(t).toLocaleDateString('en-GB',{timeZone:SITE.raid.zone,...o});
const nth=n=>n+(['th','st','nd','rd'][n%100>10&&n%100<14?0:n%10]||'th');
const patchName=t=>{const n=t.replace(/\s*Content Update Notes$/i,'');return /^[\d.]+$/.test(n)?'Patch '+n:n};
const slug=s=>s.toLowerCase().replace(/['’]/g,'').replace(/[^a-z0-9]+/g,'-');
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const rname=k=>k==='tier-mn-1'?'Midnight season 1 raids':G?.raids?.find(r=>r.slug===k)?.name||k.split('-').map((w,i)=>i&&['of','the'].includes(w)?w:w[0].toUpperCase()+w.slice(1)).join(' ');
const best=r=>!r?'':r[3]?r[3]+'/'+r[0]+' Mythic':r[2]?r[2]+'/'+r[0]+' Heroic':r[1]?r[1]+'/'+r[0]+' Normal':'';
// Realm rank for the hardest difficulty with a kill
const rankOf=k=>{const r=D.raids[k],d=r&&(r.mythic_bosses_killed?'mythic':r.heroic_bosses_killed?'heroic':'normal');return d&&G.ranks?.[k]?.[d]};
const pic=(u,c='')=>safe(u)?`<img class="${c}" src="${safe(u)}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">`:`<span class="noimg ${c}"></span>`;
function weekStart(){const d=new Date();d.setUTCHours(4,0,0,0);while(d.getUTCDay()!==3||d>Date.now())d.setUTCDate(d.getUTCDate()-1);return +d}
// Works out who is active, what is missing and what everyone did this week. Used by every page.
function guildData(){
 const R=weekStart(),M=D.members;
 const newest=Math.max(...M.filter(m=>m.gearAt&&Date.now()-new Date(m.gearAt)<60*DAY).map(m=>m.ilvl||0),1);
 const squish=M.filter(m=>m.ilvl>newest*1.15&&m.gearAt).map(m=>m.gearAt).sort().pop()||'';
 const order=Object.keys((M.find(m=>m.raid&&Object.keys(m.raid).length)||{raid:{}}).raid);
 // The newest raid that has opened, so the site moves on by itself on release day.
 const open=(G?.raids||[]).filter(r=>r.start&&+new Date(r.start)<=Date.now()&&r.encounters.length>1&&D.raids[r.slug]).sort((a,b)=>b.start.localeCompare(a.start))[0];
 const cur=open?.slug||order.find(k=>{const r=D.raids[k];return r&&r.total_bosses>1&&r.normal_bosses_killed+r.heroic_bosses_killed+r.mythic_bosses_killed>0})||order[0];
 M.forEach((m,i)=>{
  m.i=i;m.ilvl=Math.round(m.ilvl||0);m.c=COLORS[m.cls]||'#fff';m.key=plain(m.n);
  const seen={},rid=r=>r.l+'@'+Math.round(new Date(r.t)/6e5),all=[...(m.week||[]),...(m.recent||[]),...(m.prev||[]),...(m.blizzRuns||[])].filter(r=>{const k=r.url||rid(r);if(seen[k]||(!r.url&&(seen[rid({l:r.l,t:+new Date(r.t)-6e5})]||seen[rid({l:r.l,t:+new Date(r.t)+6e5})])))return false;return seen[k]=seen[rid(r)]=1}).sort((a,b)=>b.l-a.l);
  m.W={week:all.filter(r=>+new Date(r.t)>=R),prev:all.filter(r=>+new Date(r.t)<R&&+new Date(r.t)>=R-7*DAY)};
  // gear saved before the game's item levels were lowered
  m.old=!m.ilvl||m.ilvl>newest*1.15||(m.gearAt||'')<=squish;
  m.kw=(m.kills||[]).filter(k=>+new Date(k.t)>=R);m.kc=m.kw.filter(k=>slug(k.r)===cur);
  const last=m.login?+new Date(m.login):Math.max(+new Date(m.gearAt||0),+new Date(m.seen||0),...(m.recent||[]).map(r=>+new Date(r.t)));
  m.active=!m.old&&Date.now()-last<ACTIVE_DAYS*DAY;
  m.low=!m.old&&m.ilvl<newest*.9; // still gearing up: enchants not expected yet
  m.miss=m.old||m.low?[]:ENCHANT.filter(s=>{const g=m.gear[s];return g&&g.q!==6&&!(s==='offhand'&&(g.x||/shield|offhand/.test(g.i)))&&!g.e.length});
  m.holes=m.old||m.low?0:Object.values(m.gear).reduce((n,g)=>n+(g.o||0),0);
  m.gems=m.old?0:Object.values(m.gear).reduce((n,g)=>n+g.g.length,0);
 });
 return {M,cur,order,newest};
}
// Raid nights are set in server time, so summer time never shifts the countdown.
function zoneTime(y,mo,d,h){let t=Date.UTC(y,mo,d,h);for(let i=0;i<2;i++){const p=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:SITE.raid.zone,hourCycle:'h23',year:'numeric',month:'numeric',day:'numeric',hour:'numeric'}).formatToParts(t).map(x=>[x.type,+x.value]));t+=Date.UTC(y,mo,d,h)-Date.UTC(p.year,p.month-1,p.day,p.hour)}return t}
function nextRaid(now=Date.now()){
 const p=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:SITE.raid.zone,year:'numeric',month:'numeric',day:'numeric'}).formatToParts(now).map(x=>[x.type,+x.value]));
 for(let i=0;i<8;i++){const d=new Date(Date.UTC(p.year,p.month-1,p.day+i));if(!SITE.raid.days.includes(d.getUTCDay()))continue;
  const a=[d.getUTCFullYear(),d.getUTCMonth(),d.getUTCDate()],s=zoneTime(...a,SITE.raid.start),e=zoneTime(...a,SITE.raid.end);if(e>now)return{s,e,on:s<=now}}
}
function countdown(el){
 const f=()=>{const r=nextRaid();if(!r){el.hidden=true;return}
  const when=new Date(r.s).toLocaleDateString('en-GB',{timeZone:SITE.raid.zone,weekday:'long'});
  if(r.on){el.innerHTML='<b class="clock">Raid night</b><span>On the calendar until '+SITE.raid.end+':00 server time</span>';return}
  let s=Math.max(0,Math.floor((r.s-Date.now())/1e3));const v=[[Math.floor(s/86400),'d'],[Math.floor(s/3600)%24,'h'],[Math.floor(s/60)%60,'m'],[s%60,'s']];
  el.innerHTML='<b class="clock" role="timer" aria-live="off">'+(v[0][0]?v:v.slice(1)).map(([n,u])=>`<i>${String(n).padStart(u==='d'?1:2,'0')}<small>${u}</small></i>`).join('')+'</b><span>Next raid: '+when+' at '+SITE.raid.start+':00 server time</span>'};
 f();setInterval(f,1e3)}
// A stream is live when Twitch has a current picture for it. Offline channels get redirected to a placeholder.
const live=Promise.all(SITE.streams.map(async s=>{const u=`https://static-cdn.jtvnw.net/previews-ttv/live_user_${s.user}-1280x720.jpg`;try{const r=await fetch(u+'?'+Date.now(),{cache:'no-store'});return{...s,img:u,on:r.ok&&!r.redirected}}catch(e){return{...s,on:null}}}));
// Top bar and footer
const PAGES=[['index.html','Home'],['roster.html','Roster'],['raids.html','Raids'],['news.html','News'],['join.html','Join us']];
const here=location.pathname.split('/').pop()||'index.html';
const talk=()=>SITE.discord?`<a class="btn ghost" href="${safe(SITE.discord)}" target="_blank" rel="noopener">Join our Discord</a>`:'';
$('nav').innerHTML=`<a class="mark" href="index.html" aria-label="Fugitives, home"><img src="assets/icon.svg" alt=""></a><nav aria-label="Pages">${PAGES.map(([u,n])=>`<a href="${u}"${u===here?' aria-current="page"':''}>${n}</a>`).join('')}</nav><a class="onair" id="onair" hidden></a>`;
live.then(L=>{const on=L.filter(s=>s.on);if(!on.length)return;const a=$('onair');a.hidden=false;a.href=here==='index.html'?'#live':'index.html#live';a.innerHTML='<i></i>'+esc(on.map(s=>s.name).join(' and '))+' live'});
addEventListener('DOMContentLoaded',()=>{
 const f=$('foot-site');if(f)f.innerHTML=`<img src="assets/logo.svg" alt="Fugitives" width="220" height="71"><p>${SITE.streams.map(s=>`<a href="https://www.twitch.tv/${s.user}" target="_blank" rel="noopener">${s.name} on Twitch</a>`).join('')}<a href="https://www.warcraftlogs.com/guild/eu/kazzak/fugitives" target="_blank" rel="noopener">Warcraft Logs</a><a href="https://raider.io/guilds/eu/kazzak/Fugitives" target="_blank" rel="noopener">Raider.IO</a><a href="recruit.html">Find players</a></p><p class="soft">Guild data from Blizzard and Raider.IO${D?', updated '+ago(D.at):''}. Fan site, not affiliated with Blizzard Entertainment.</p>`;
});
// Light that follows the pointer, and a slight tilt on large cards
if(matchMedia('(hover:hover)').matches&&!calm)document.addEventListener('pointermove',e=>{const c=e.target.closest?.('.lit');if(!c)return;const b=c.getBoundingClientRect(),x=(e.clientX-b.left)/b.width,y=(e.clientY-b.top)/b.height;c.style.setProperty('--x',x*100+'%');c.style.setProperty('--y',y*100+'%');c.style.setProperty('--rx',(.5-y)*5+'deg');c.style.setProperty('--ry',(x-.5)*5+'deg')},{passive:true});
