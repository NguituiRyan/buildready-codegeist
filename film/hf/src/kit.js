// Shared helpers. P is the scene's id prefix; every state is a function of timeline time.
const $=s=>document.getElementById(P+"-"+s), tl=gsap.timeline({paused:true}), NS="http://www.w3.org/2000/svg";
// camera: put shot point (cx,cy) on frame point (ax,ay) at zoom z
const V=(cx,cy,z,ax=960,ay=540)=>({x:ax-cx*z,y:ay-cy*z,scale:z});
const put=(el,v)=>gsap.set(el,v);
const cam=(el,t,v,dur=.55,ease="power3.inOut")=>tl.to(el,{...v,duration:dur,ease},t);
const mk=(tag,at,par)=>{const e=document.createElementNS(NS,tag);for(const k in at)e.setAttribute(k,at[k]);par.appendChild(e);return e};
// a number that writes itself somewhere; safe to seek because the setter does the work, not a callback
const cell=(v,fn)=>{let x=v;fn(v);return{get v(){return x},set v(n){x=n;fn(n)}}};
// directional shutter smear on the lens, only while something moves fast
const smear=(id,t,dur,sx,sy)=>{const el=$(id),f=document.getElementById(P+"-"+id+"-f").firstElementChild;
  const c=cell(0,n=>{el.style.filter=n<.02?"none":`url(#${P}-${id}-f)`;f.setAttribute("stdDeviation",`${(sx*n).toFixed(2)} ${(sy*n).toFixed(2)}`)});
  tl.fromTo(c,{v:0},{v:1,duration:dur*.5,ease:"sine.in",immediateRender:false},t).to(c,{v:0,duration:dur*.5,ease:"sine.out"},t+dur*.5)};
// soft light: a hole in a dark layer. rect is in the parent's units
const light=(id,r,{a=.57,soft=9,big=1300}={})=>{const el=$(id),s={...r};
  const draw=()=>{el.style.left=s.x-big+"px";el.style.top=s.y-big+"px";el.style.width=s.w+2*big+"px";el.style.height=s.h+2*big+"px"};
  el.style.boxShadow=`inset 0 0 ${soft}px ${big}px rgba(5,32,24,${a})`;el.style.boxSizing="border-box";gsap.set(el,{opacity:0});draw();
  const o={};for(const k of["x","y","w","h"])Object.defineProperty(o,k,{get:()=>s[k],set:v=>{s[k]=v;draw()},enumerable:true});
  return{on:(t,d=.3)=>tl.to(el,{opacity:1,duration:d,ease:"power2.out"},t),off:(t,d=.22)=>tl.to(el,{opacity:0,duration:d,ease:"power2.in"},t),
    to:(t,q,d=.34)=>tl.to(o,{...q,duration:d,ease:"power3.inOut"},t)}};
// PCB trace: mask-green casing, gold line; pts are corners, w is the gold width in the parent's units
const trace=(svg,pts,{w=4,via=[],casing=true}={})=>{const g=mk("g",{fill:"none","stroke-linejoin":"round","stroke-linecap":"round"},$(svg));
  const d="M"+pts.map(p=>p.join(" ")).join("L"),ps=[];
  if(casing)ps.push(mk("path",{d,stroke:"#0C3B2C","stroke-width":w*2.7,pathLength:1000,"stroke-dasharray":"1000 2000","stroke-dashoffset":1020},g));
  ps.push(mk("path",{d,stroke:"#E0AE4F","stroke-width":w,pathLength:1000,"stroke-dasharray":"1000 2000","stroke-dashoffset":1020},g));
  let L=[0];for(let i=1;i<pts.length;i++)L.push(L[i-1]+Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]));
  return{g,ps,at:i=>L[i]/L[L.length-1],draw(t,dur=.36,from=0,to=1,ease="power3.inOut"){tl.fromTo(ps,{strokeDashoffset:from?1000*(1-from):1020},{strokeDashoffset:1000*(1-to),duration:dur,ease,immediateRender:false},t);return this},
    erase(t,dur=.3){tl.to(ps,{strokeDashoffset:-1020,duration:dur,ease:"power2.in"},t);return this}}};
// via ring: gold annulus with a dark centre
const via=(svg,x,y,r=13)=>{const g=mk("g",{},$(svg));mk("circle",{cx:x,cy:y,r:r*1.42,fill:"#0C3B2C"},g);mk("circle",{cx:x,cy:y,r,fill:"#E0AE4F"},g);mk("circle",{cx:x,cy:y,r:r*.5,fill:"#07110D"},g);
  gsap.set(g,{scale:0,svgOrigin:x+" "+y});return{g,pop:(t,d=.24)=>tl.to(g,{scale:1,duration:d,ease:"back.out(1.7)"},t),out:(t,d=.16)=>tl.to(g,{scale:0,duration:d,ease:"power2.in"},t)}};
// silkscreen print: a hard-edged squeegee pass
const INS={r:"inset(-12% 101% -12% -2%)",l:"inset(-12% -2% -12% 101%)",d:"inset(-12% -2% 112% -2%)",u:"inset(112% -2% -12% -2%)"};
const print=(id,t,dur=.32,dir="r",ease="power2.inOut")=>tl.fromTo($(id),{clipPath:INS[dir]},{clipPath:"inset(-12% -2% -12% -2%)",duration:dur,ease},t);
const wipe=(id,t,dur=.22,dir="l")=>tl.to($(id),{clipPath:INS[dir],duration:dur,ease:"power2.in"},t);
const chip=(id,t,dur=.3)=>tl.fromTo($(id),{scaleX:0,transformOrigin:"0% 50%"},{scaleX:1,duration:dur,ease:"power4.out"},t);
const swap=(id,t,on=1)=>tl.set($(id),{opacity:on},t);
// cursor: tip at (x,y) in the parent's units
const cursor=(id,x,y,s=1)=>{const el=$(id);gsap.set(el,{x,y,scale:s,transformOrigin:"0 0",opacity:0});return{show:(t,d=.12)=>tl.to(el,{opacity:1,duration:d},t),hide:(t,d=.12)=>tl.to(el,{opacity:0,duration:d},t),
  go:(t,x,y,d=.45)=>tl.to(el,{x,y,duration:d,ease:"power2.inOut"},t),press:t=>{tl.to(el,{scale:s*.82,duration:.07,ease:"power2.in"},t-.07);tl.to(el,{scale:s,duration:.2,ease:"power2.out"},t+.03)}}};
const press=(id,t)=>{tl.to($(id),{opacity:.3,duration:.05},t-.02);tl.to($(id),{opacity:0,duration:.22},t+.08)};
// a fixed track point of a held 3D pose, moved by the slight push s the clip has by then
const pt=(tk,f,k,d,s=1)=>{const p=tk&&tk[f]&&tk[f][k]||d;return[960+(p[0]-960)*s,540+(p[1]-540)*s]};
const push=(t,s,dur=.9)=>tl.to($("push"),{scale:s,duration:dur,ease:"power2.inOut"},t);
