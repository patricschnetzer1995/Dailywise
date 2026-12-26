// Bühne für die Filme: läuft im Browser, zeichnet ein Bild zu einer beliebigen Zeit. Benutzt von tools/film.mjs.
const W=1080,H=1920,BILDER={},FILM={sprites:[],szenen:{}};
let c;
const klemm=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),misch=(a,b,k)=>a+(b-a)*k;
const E={lin:x=>x,io:x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2,aus:x=>1-Math.pow(1-x,3),ein:x=>x*x*x,feder:x=>x<=0?0:x>=1?1:1+Math.pow(2,-10*x)*Math.sin((x*10-.75)*2*Math.PI/3),ruck:x=>1+2.2*Math.pow(x-1,3)+1.2*Math.pow(x-1,2)};
// Fortschritt von 0 bis 1 zwischen zwei Zeitpunkten, geglättet
const K=(t,a,b,e=E.io)=>e(klemm((t-a)/(b-a)));
const sprite=(name,box,svg,q=1.3)=>FILM.sprites.push({name,box:box.length===2?[0,0,...box]:box,svg,q});
async function laden(defs){
 await Promise.all(FILM.sprites.map(async s=>{
  const [x,y,w,h]=s.box,m=90,i=new Image();
  i.src="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${x-m} ${y-m} ${w+2*m} ${h+2*m}" width="${(w+2*m)*s.q}" height="${(h+2*m)*s.q}">${defs}${s.svg}</svg>`);
  try{await i.decode()}catch(e){throw new Error("Figur ist nicht lesbar: "+s.name)}
  const k=document.createElement("canvas");k.width=Math.round((w+2*m)*s.q);k.height=Math.round((h+2*m)*s.q);k.getContext("2d").drawImage(i,0,0,k.width,k.height);
  BILDER[s.name]={k,w,h,m};
 }));
}
// Bild zeichnen. px, py: Ankerpunkt als Anteil der Grösse
function I(n,x,y,o={}){
 const b=BILDER[n];if(!b)throw new Error("Figur fehlt: "+n);const{s=1,sx=1,sy=1,r=0,a=1,px=.5,py=.5}=o;if(a<=0)return;
 c.save();c.globalAlpha*=a;c.translate(x,y);if(r)c.rotate(r);c.scale(s*sx,s*sy);c.drawImage(b.k,-b.w*px-b.m,-b.h*py-b.m,b.w+2*b.m,b.h+2*b.m);c.restore();
}
const gruppe=(x,y,o,f)=>{c.save();c.globalAlpha*=o.a??1;c.translate(x,y);if(o.r)c.rotate(o.r);c.scale((o.s??1)*(o.sx??1),(o.s??1)*(o.sy??1));f();c.restore()};
const kamera=(x,y,z,f)=>{c.save();c.translate(W/2,H/2);c.scale(z,z);c.translate(-x,-y);f();c.restore()};
const flaeche=(f,x=0,y=0,w=W,h=H)=>{c.fillStyle=f;c.fillRect(x,y,w,h)};
const verlauf=(x0,y0,x1,y1,...S)=>{const g=c.createLinearGradient(x0,y0,x1,y1);S.forEach((s,i)=>g.addColorStop(i/(S.length-1),s));return g};
const schein=(x,y,r,f,a=1)=>{const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,f);g.addColorStop(1,f+"00");c.save();c.globalAlpha*=a;c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r);c.restore()};
const schatten=(x,y,rx,ry=rx*.12,a=.28)=>gruppe(x,y,{sy:ry/rx},()=>schein(0,0,rx,"#2a1c12",a));
const text=(t,x,y,g,o={})=>{c.save();c.globalAlpha*=o.a??1;c.font=`${o.w??650} ${g}px ${o.f??"Inter"}`;c.letterSpacing=`${(o.ls??-.02)*g}px`;c.textAlign=o.al??"center";c.textBaseline="alphabetic";c.fillStyle=o.c??"#fffdf8";c.fillText(t,x,y);c.restore()};
const linie=(P,f,b,k=1,o={})=>{let L=0;const D=P.slice(1).map((p,i)=>Math.hypot(p[0]-P[i][0],p[1]-P[i][1]));L=D.reduce((a,b)=>a+b,0)*k;c.save();c.strokeStyle=f;c.lineWidth=b;c.lineCap=c.lineJoin="round";if(o.dash)c.setLineDash(o.dash);c.beginPath();c.moveTo(...P[0]);for(let i=0;i<D.length&&L>0;i++){const q=Math.min(1,L/D[i]);c.lineTo(misch(P[i][0],P[i+1][0],q),misch(P[i][1],P[i+1][1],q));L-=D[i]}c.stroke();c.restore()};
const zufall=n=>{const x=Math.sin(n*127.1+311.7)*43758.5453;return x-Math.floor(x)};
// Staub im Licht, bringt Leben in ruhige Bilder
const staub=(t,n=26,a=.35)=>{for(let i=0;i<n;i++){const x=(zufall(i)*W+t*(6+zufall(i+50)*14))%W,y=(zufall(i+9)*1500+Math.sin(t*.4+i)*30-t*8+3000)%1500;c.globalAlpha=a*(.4+.6*Math.sin(t*.9+i*2)**2);c.fillStyle="#fffdf8";c.beginPath();c.arc(x,y+80,1.5+zufall(i+3)*3,0,7);c.fill()}c.globalAlpha=1};
const vignette=(a=.3)=>{const g=c.createRadialGradient(W/2,H*.44,H*.3,W/2,H*.46,H*.68);g.addColorStop(0,"#1a120c00");g.addColorStop(1,"#1a120c");c.save();c.globalAlpha=a;c.fillStyle=g;c.fillRect(0,0,W,H);c.restore()};

// Untertitel: höchstens zwei Zeilen, das gesprochene Wort leuchtet
function zeilen(t,g,b){c.font=`650 ${g}px Inter`;c.letterSpacing=`${-.015*g}px`;const L=[[]];for(const w of t.split(" ")){const z=L.at(-1);if(z.length&&c.measureText([...z,w].join(" ")).width>b)L.push([w]);else z.push(w)}return L}
function untertitel(s,t){
 const a=Math.min(K(t,s.t-.12,s.t+.1),1-K(t,s.t+s.d+.12,s.t+s.d+.3));if(a<=0)return;c.save();
 const g=47,L=zeilen(s.text,g,860),h=62,n=s.text.length;
 // Lange Sätze in Blöcke zu zwei Zeilen teilen
 const B=[];for(let i=0;i<L.length;i+=2)B.push(L.slice(i,i+2));
 let z=0;const V=B.map(b=>{const v=z;z+=b.flat().join(" ").length+1;return v}),p=klemm((t-s.t)/s.d)*n;let k=0;V.forEach((v,i)=>{if(p>=v-1)k=i});
 const b=B[k],y=1716-(b.length-1)*h/2;let br=0;for(const l of b)br=Math.max(br,c.measureText(l.join(" ")).width);
 c.globalAlpha=a*.74;c.fillStyle="#191512";c.beginPath();c.roundRect(W/2-br/2-38,y-62,br+76,b.length*h+34,34);c.fill();
 let q=V[k];c.textBaseline="alphabetic";c.textAlign="left";
 b.forEach((l,i)=>{let x=W/2-c.measureText(l.join(" ")).width/2;for(const w of l){const an=p>=q-.5;c.globalAlpha=a*(an?1:.56);c.fillStyle="#fffdf8";c.fillText(w,x,y+i*h);x+=c.measureText(w+" ").width;q+=w.length+1}});
 c.restore();
}
// Übergänge: b liegt schon auf der Leinwand, die neue Szene kommt darüber
function uebergang(art,k,zeichne){
 if(k>=1)return zeichne();c.save();
 if(art==="kreis"){c.beginPath();c.arc(W/2,820,E.io(k)*1450+1,0,7);c.clip()}
 else if(art==="hoch"){const y=(1-E.io(k))*H;c.beginPath();c.rect(0,y,W,H);c.clip();c.translate(0,y*.35)}
 else if(art==="seite"){const x=(1-E.io(k))*W;c.beginPath();c.rect(x,0,W,H);c.clip();c.translate(x*.35,0)}
 else c.globalAlpha=E.io(k);
 zeichne();c.restore();
}
const lw=document.createElement("canvas"),lc=lw.getContext("2d");
let PLAN;
function bild(t){
 const T=PLAN.szenen;let k=0;T.forEach((s,i)=>{if(t>=s.t)k=i});
 const s=T[k],v=T[k-1],u=.7,x=(t-s.t)/u;
 const male=(z)=>{c.save();FILM.szenen[z.name].f(t-z.t,z.d,z.saetze.map(q=>q.t-z.t));c.restore()};
 c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;
 if(v&&x<1){male(v);const art=FILM.szenen[s.name].ein||"blende";
  if(art==="blende"){lw.width=W;lw.height=H;const h=c;c=lc;male(s);c=h;c.globalAlpha=E.io(x);c.drawImage(lw,0,0);c.globalAlpha=1}else uebergang(art,x,()=>male(s))}
 else male(s);
 for(const z of [v,s])if(z)for(const q of z.saetze)if(!FILM.szenen[z.name].stumm)untertitel(q,t);
 const e=Math.min(K(t,0,.5),1-K(t,PLAN.d-.6,PLAN.d-.05));if(e<1){c.globalAlpha=1-e;flaeche("#12100e");c.globalAlpha=1}
}
