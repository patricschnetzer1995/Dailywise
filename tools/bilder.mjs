// Macht aus den gezeichneten Quellen in art/quelle/*.svg die fertigen Bilder art/*.webp.
// Aufruf: node tools/bilder.mjs [name ...]   (ohne Namen: alle, deren Bild fehlt oder älter ist)
// Hintergrund, Licht und Schatten kommen von hier, damit alle Bilder gleich aussehen.
import {createRequire} from "node:module";
import {readFileSync,writeFileSync,readdirSync,existsSync,statSync} from "node:fs";
import {dirname,join} from "node:path";
import {fileURLToPath} from "node:url";
const root=join(dirname(fileURLToPath(import.meta.url)),".."),Q=join(root,"art/quelle"),Z=join(root,"art");

export const FARBEN={weiss:"#fffdf8",papier:"#f6f1e7",creme:"#eadfca",sand:"#d9c7a5",ocker:"#cfa863",terra:"#c78468",rost:"#a3604a",rose:"#dfb6a7",salbei:"#afbea2",moos:"#7f9775",wald:"#506752",nebel:"#cddce2",himmel:"#a5c3d1",petrol:"#5b879b",blau:"#28527a",nacht:"#24384d",flieder:"#cbbfd3",pflaume:"#8d7796",stein:"#bcb6aa",grau:"#777a7d",tinte:"#2f3133",holz:"#95745a",dunkelholz:"#5f4837",haut:"#e2c3a5",hautdunkel:"#b08263"};
export const GRUND={geschichte:"#ece2d3",schweiz:"#efdfd8",geografie:"#dce7ea",persoenlichkeiten:"#eadfdc",natur:"#e1e8d9",koerper:"#f1e0da",psychologie:"#e6e0eb",technik:"#dee5ea",weltall:"#dcdfeb",wirtschaft:"#e7e5d5",politik:"#e2e4ea",klima:"#dbe7ec",ki:"#e2e1ee",wissenschaft:"#dfeae6",musik:"#f0e2dc",religion:"#efe4d4",sport:"#dfe9dc",kunst:"#eee1d2",essen:"#f2e8d2",sprache:"#ebe1e5"};

const vol=(id,r,dx,dy,hell,dunkel,sr,sy,so,feld='x="-60" y="-60" width="1120" height="920"')=>`<filter id="${id}" filterUnits="userSpaceOnUse" ${feld} color-interpolation-filters="sRGB">
<feGaussianBlur in="SourceAlpha" stdDeviation="${r}" result="b"/>
<feOffset in="b" dx="${-dx}" dy="${-dy}" result="o1"/><feComposite in="SourceAlpha" in2="o1" operator="out" result="i1"/><feFlood flood-color="#3a2c22" flood-opacity="${dunkel}"/><feComposite in2="i1" operator="in" result="d"/>
<feOffset in="b" dx="${dx}" dy="${dy}" result="o2"/><feComposite in="SourceAlpha" in2="o2" operator="out" result="i2"/><feFlood flood-color="#ffffff" flood-opacity="${hell}"/><feComposite in2="i2" operator="in" result="h"/>
<feGaussianBlur in="SourceAlpha" stdDeviation="${sr}"/><feOffset dy="${sy}" result="s"/><feFlood flood-color="#3a2c22" flood-opacity="${so}"/><feComposite in2="s" operator="in" result="dr"/>
<feMerge><feMergeNode in="dr"/><feMergeNode in="SourceGraphic"/><feMergeNode in="d"/><feMergeNode in="h"/></feMerge></filter>`;
const schrift=(n,d)=>`@font-face{font-family:${n};src:url(data:font/woff2;base64,${readFileSync(join(root,"fonts",d)).toString("base64")});font-weight:100 900}`;
const DEFS=`<defs><style>${schrift("Inter","inter.woff2")}${schrift("Lesen","serif.woff2")}text{font-family:Inter;font-weight:600}.serif{font-family:Lesen}</style>${vol("gross",22,15,17,.42,.3,16,14,.15)}${vol("klein",8,5,6,.4,.26,7,6,.14)}
<filter id="weich" filterUnits="userSpaceOnUse" x="-60" y="-60" width="1120" height="920"><feGaussianBlur stdDeviation="16"/></filter>
<radialGradient id="licht" cx=".42" cy=".34" r=".75"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>`;

// Gleiche Plastik für die Figuren im Film (tools/film.mjs), dort ist die Zeichenfläche grösser
export const FILTER=laden=>{const f='x="-420" y="-420" width="2400" height="2400"';return `<defs><style>${["Inter:inter.woff2","Lesen:serif.woff2"].map(x=>{const[n,d]=x.split(":");return `@font-face{font-family:${n};src:url(data:font/woff2;base64,${laden(d)});font-weight:100 900}`}).join("")}text{font-family:Inter}.serif{font-family:Lesen}</style>${vol("gross",18,12,14,.4,.3,14,12,.2,f)}${vol("klein",7,5,6,.36,.26,7,6,.16,f)}</defs>`};

const erlaubt=new Set(Object.values(FARBEN));
export function pruefe(name,s){
  const f=[];
  if(!/viewBox="0 0 1000 800"/.test(s))f.push('viewBox muss "0 0 1000 800" sein');
  const t=(s.match(/data-thema="(\w+)"/)||[])[1];if(!GRUND[t])f.push("data-thema fehlt oder ist unbekannt");
  const w=[...new Set((s.match(/#[0-9a-fA-F]{3,8}\b(?=["; ])/g)||[]).filter(c=>!erlaubt.has(c.toLowerCase())))];if(w.length)f.push("Farben ausserhalb der Palette: "+w.join(", "));
  if(/<image|<script|<foreignObject/.test(s))f.push("image, script und foreignObject sind nicht erlaubt");
  if(!/filter="url\(#gross\)"/.test(s))f.push('das Hauptmotiv braucht filter="url(#gross)"');
  return {thema:t,fehler:f};
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
  const alle=readdirSync(Q).filter(f=>f.endsWith(".svg")).map(f=>f.slice(0,-4));
  const arg=process.argv.slice(2);
  const tun=arg.length?arg:alle.filter(n=>{const z=join(Z,n+".webp");return !existsSync(z)||statSync(z).mtimeMs<statSync(join(Q,n+".svg")).mtimeMs});
  let schlecht=0;const gut=[];
  for(const n of tun){const s=readFileSync(join(Q,n+".svg"),"utf8"),p=pruefe(n,s);if(p.fehler.length){schlecht++;console.error("FEHLER "+n+": "+p.fehler.join("; "))}else gut.push([n,s,p.thema])}
  if(gut.length){
    const {chromium}=createRequire(import.meta.url)("playwright");
    const b=await chromium.launch(),p=await b.newPage();
    for(const [n,s,t] of gut){
      const innen=s.replace(/^[\s\S]*?<svg[^>]*>/,"").replace(/<\/svg>\s*$/,"");
      const svg=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 800" width="1500" height="1200">${DEFS}<rect width="1000" height="800" fill="${GRUND[t]}"/><rect width="1000" height="800" fill="url(#licht)"/>${innen}</svg>`;
      const r=await p.evaluate(async svg=>{const i=new Image();i.src="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(svg);try{await i.decode()}catch(e){return null}const c=document.createElement("canvas");c.width=1500;c.height=1200;c.getContext("2d").drawImage(i,0,0);return c.toDataURL("image/webp",.9)},svg);
      if(!r){schlecht++;console.error("FEHLER "+n+": SVG ist nicht lesbar");continue}
      const d=Buffer.from(r.split(",")[1],"base64");writeFileSync(join(Z,n+".webp"),d);console.log(n+".webp",Math.round(d.length/1024)+" KB");
    }
    await b.close();
  }
  process.exit(schlecht?1:0);
}
