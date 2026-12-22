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
// pointer: the row stays white inside a gold trace frame (45-degree corners, via at the top left); a white veil lets everything else fade back into the paper, only while pointed at
const light=(id,r,{z=3,a=.58}={})=>{const el=$(id),s={...r,z,k:0};el.style.cssText="position:absolute;left:0;top:0;width:100%;height:100%";
  const sv=mk("svg",{width:"100%",height:"100%",style:"position:absolute;left:0;top:0;overflow:visible",fill:"none","stroke-linejoin":"round"},el),D=mk("path",{fill:"#fff","fill-rule":"evenodd","fill-opacity":a,style:"opacity:0"},sv),
    dash={pathLength:1000,"stroke-dasharray":"1000 2000","stroke-dashoffset":1020},K=mk("path",{stroke:"#0C3B2C",...dash},sv),G=mk("path",{stroke:"#E0AE4F",...dash},sv),O=["#0C3B2C","#E0AE4F","#07110D"].map(f=>mk("circle",{fill:f},sv));
  const draw=()=>{const{x,y,w,h,z,k}=s,c=Math.min(16/z,h*.3),q=`M${x} ${y}L${x+w-c} ${y}L${x+w} ${y+c}L${x+w} ${y+h-c}L${x+w-c} ${y+h}L${x+c} ${y+h}L${x} ${y+h-c}Z`;
    D.setAttribute("d","M-3000 -3000H6000V6000H-3000Z"+q);K.setAttribute("d",q);G.setAttribute("d",q);K.setAttribute("stroke-width",9/z);G.setAttribute("stroke-width",4.4/z);[17,12.5,6].forEach((r,i)=>{O[i].setAttribute("cx",x);O[i].setAttribute("cy",y);O[i].setAttribute("r",Math.max(0,r*k/z))})};draw();
  const o={};for(const n of["x","y","w","h","z","k"])Object.defineProperty(o,n,{get:()=>s[n],set:v=>{s[n]=v;draw()},enumerable:true});
  const me={o,dim:(t,d=.25)=>(tl.to(D,{opacity:1,duration:d,ease:"power2.out"},t),me),clear:(t,d=.4)=>(tl.to(D,{opacity:0,duration:d,ease:"power2.inOut"},t),me),
    on:(t,d=.42)=>{me.dim(t+.06);tl.to(o,{k:1,duration:.2,ease:"back.out(1.7)"},t);tl.fromTo([K,G],{strokeDashoffset:1020},{strokeDashoffset:0,duration:d,ease:"power3.inOut",immediateRender:false},t+.03);return me},
    now:()=>{tl.set(D,{opacity:1},0);tl.set([K,G],{strokeDashoffset:0},0);tl.set(o,{k:1},0);return me},
    off:(t,d=.24)=>{me.clear(t,d);tl.to([K,G],{strokeDashoffset:-1020,duration:d,ease:"power2.in"},t);tl.to(o,{k:0,duration:.14},t+d-.1);return me},
    // leaves one row and draws new round the next; the veil stays
    hop:(t,q,d=.3)=>{tl.to([K,G],{strokeDashoffset:-1020,duration:.14,ease:"power2.in"},t);tl.to(o,{k:0,duration:.1},t+.04);tl.set(o,q,t+.15);tl.to(o,{k:1,duration:.2,ease:"back.out(1.7)"},t+.24);tl.fromTo([K,G],{strokeDashoffset:1020},{strokeDashoffset:0,duration:d,ease:"power3.inOut",immediateRender:false},t+.27);return me},
    to:(t,q,d=.36)=>(tl.to(o,{...q,duration:d,ease:"power3.inOut"},t),me)};return me};
// holds are never frozen: a slow push on the whole rig, taken back inside the next camera move
const hold=(t0,t1,k=1.025)=>tl.to($("rig"),{scale:k,duration:t1-t0,ease:"sine.inOut"},t0);
const rest=(t,d=.5)=>tl.to($("rig"),{scale:1,duration:d,ease:"power3.inOut"},t);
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
// a .chip has a cut-corner polygon, which GSAP cannot blend into an inset (it breaks into strips for 5 frames), so it starts from a full inset
const wipe=(id,t,dur=.22,dir="l")=>{const e=$(id),to={clipPath:INS[dir],duration:dur,ease:"power2.in"};return e.classList.contains("chip")?tl.fromTo(e,{clipPath:"inset(-12% -2% -12% -2%)"},{...to,immediateRender:false},t):tl.to(e,to,t)};
const chip=(id,t,dur=.3)=>tl.fromTo($(id),{scaleX:0,transformOrigin:"0% 50%"},{scaleX:1,duration:dur,ease:"power4.out"},t);
const swap=(id,t,on=1)=>tl.set($(id),{opacity:on},t);
// cursor: tip at (x,y) in the parent's units
const cursor=(id,x,y,s=1)=>{const el=$(id);gsap.set(el,{x,y,scale:s,transformOrigin:"0 0",opacity:0});return{show:(t,d=.12)=>tl.to(el,{opacity:1,duration:d},t),hide:(t,d=.12)=>tl.to(el,{opacity:0,duration:d},t),
  go:(t,x,y,d=.45)=>tl.to(el,{x,y,duration:d,ease:"power2.inOut"},t),press:t=>{tl.to(el,{scale:s*.82,duration:.07,ease:"power2.in"},t-.07);tl.to(el,{scale:s,duration:.2,ease:"power2.out"},t+.03)}}};
const press=(id,t)=>{tl.to($(id),{opacity:.3,duration:.05},t-.02);tl.to($(id),{opacity:0,duration:.22},t+.08)};
// a fixed track point of a held 3D pose, moved by the slight push s the clip has by then
const pt=(tk,f,k,d,s=1)=>{const p=tk&&tk[f]&&tk[f][k]||d;return[960+(p[0]-960)*s,540+(p[1]-540)*s]};
// a slow push on the clip and its callouts together, so the via rings stay on the part
const drift=(t0,t1,s=1,k=1.025,e="sine.inOut")=>{tl.to($("push"),{scale:s*k,duration:t1-t0,ease:e},t0);if($("ov"))tl.fromTo($("ov"),{scale:1,transformOrigin:"50% 50%"},{scale:k,duration:t1-t0,ease:e,immediateRender:false},t0)};
const push=(t,s,dur=.9)=>tl.to($("push"),{scale:s,duration:dur,ease:"power2.inOut"},t);
