// The Home artwork is five flat pictures. Near ones slide further than far ones; nothing is ever bent.
(()=>{
 // A layer that failed to load is asked for once more, so nobody sees the bridge without the characters
 for(const i of document.querySelectorAll('#scene img')){const again=()=>{const u=i.src;setTimeout(()=>i.src=u+'?again',800)};
  if(i.complete&&!i.naturalWidth)again();else i.addEventListener('error',again,{once:true})}
 if(calm)return;
 const box=$('hero'),L=[...document.querySelectorAll('#scene .l')].map(e=>({e,m:+e.dataset.m,s:+e.dataset.s}));
 const mouse=matchMedia('(hover:hover)').matches;
 let tx=0,ty=0,x=0,y=0,id=0,seen=true,last='';
 function frame(t){
  if(!mouse){tx=Math.sin(t/2900)*.6;ty=0}
  x+=(tx-x)*.07;y+=(ty-y)*.07;
  const k=Math.min(1,Math.max(.55,box.clientWidth/1440)),sc=Math.min(scrollY,box.clientHeight),key=x.toFixed(3)+y.toFixed(3)+sc;
  if(key!==last){last=key;for(const l of L)l.e.style.transform=`translate3d(${(-x*l.m*k).toFixed(2)}px,${(-y*l.m*.3*k+sc*l.s).toFixed(2)}px,0)`}
  id=seen&&!document.hidden?requestAnimationFrame(frame):0}
 const wake=()=>{if(!id&&seen&&!document.hidden)id=requestAnimationFrame(frame)};
 if(mouse)addEventListener('pointermove',e=>{tx=e.clientX/innerWidth*2-1;ty=e.clientY/innerHeight*2-1},{passive:true});
 new IntersectionObserver(e=>{seen=e[0].isIntersecting;$('scene').classList.toggle('rest',!seen);wake()}).observe(box);
 document.addEventListener('visibilitychange',wake);wake();
})();
