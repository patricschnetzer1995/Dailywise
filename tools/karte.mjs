// Zeichnet Karten und Globen aus echten Geodaten als Quelle für art/quelle/. Daten: Natural Earth, gemeinfrei.
// Vorbereitung:  npm i --prefix /tmp/karte world-atlas@2 d3-geo@3 topojson-client@3 shapefile@0.6
// Karte:   node tools/karte.mjs art/quelle/id-2.svg --thema schweiz --mitte 8.2,46.8 --breite 480 --haupt Switzerland [--farbe terra]
//            [--name Frankreich,5.6,47.1 ...] [--punkt Bern,7.447,46.948 ...]
// Globus:  node tools/karte.mjs art/quelle/id-2.svg --thema geografie --globus 10,30 [--haupt Switzerland] [--punkt ...]
// --mitte und --globus: Länge,Breite der Mitte. --breite: Kilometer von links nach rechts.
// --haupt: hervorgehobene Länder, englische Namen, mit Komma getrennt. --name: Schriftzug, --punkt: Ort mit Schriftzug.
import {readFileSync,writeFileSync,existsSync,mkdirSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {createRequire} from "node:module";
import {join} from "node:path";
import {pathToFileURL} from "node:url";
import {FARBEN as F,GRUND} from "./bilder.mjs";

const K=process.env.KARTE||"/tmp/karte",M=join(K,"node_modules"),stopp=t=>{console.error(t);process.exit(1)};
if(!existsSync(join(M,"shapefile")))stopp("Zuerst ausführen: npm i --prefix /tmp/karte world-atlas@2 d3-geo@3 topojson-client@3 shapefile@0.6");
const paket=n=>{const p=JSON.parse(readFileSync(join(M,n,"package.json"),"utf8"));return import(pathToFileURL(join(M,n,p.module||p.main)))};
const geo=await paket("d3-geo"),{feature,mesh}=await paket("topojson-client"),shp=createRequire(import.meta.url)(join(M,"shapefile"));

const [ziel,...rest]=process.argv.slice(2),A={punkt:[],name:[]};
for(let i=0;i<rest.length;i+=2){const k=rest[i].slice(2);Array.isArray(A[k])?A[k].push(rest[i+1]):A[k]=rest[i+1]}
if(!ziel||!GRUND[A.thema]||!(A.mitte&&A.breite||A.globus))stopp("Es fehlen Angaben, siehe Kopf dieser Datei.");

// Seen und Flüsse kommen direkt von Natural Earth und bleiben in /tmp/karte liegen.
async function natur(name){
  const d=join(K,"ne"),z=join(d,name+".zip");
  if(!existsSync(join(d,name+".shp"))){
    mkdirSync(d,{recursive:true});
    execFileSync("curl",["-sSf","--retry","3","-o",z,`https://naturalearth.s3.amazonaws.com/10m_physical/${name}.zip`]);
    execFileSync("unzip",["-qo",z,"-d",d]);
  }
  return (await shp.read(join(d,name+".shp"),undefined,{encoding:"utf-8"})).features.filter(f=>f.geometry);
}

const haupt=(A.haupt||"").split(",").filter(Boolean),farbe=F[A.farbe||"terra"],km=+A.breite,globus=!!A.globus;
const W=JSON.parse(readFileSync(join(M,`world-atlas/countries-${!globus&&km<3000?"10m":globus?"110m":"50m"}.json`),"utf8")),L=feature(W,W.objects.countries).features;
// Einzelne winzige Inseln sind in den Daten verkehrt herum gezeichnet und würden die ganze Karte füllen.
for(const l of L)if(l.geometry.type==="MultiPolygon")l.geometry.coordinates=l.geometry.coordinates.filter(c=>geo.geoArea({type:"Polygon",coordinates:c})<2*Math.PI);
for(const h of haupt)if(!L.some(l=>l.properties.name===h))stopp(`Land unbekannt: ${h}. Mit gleichem Buchstaben: ${L.map(l=>l.properties.name).filter(n=>n[0]===h[0]).join(", ")}`);
const gross=l=>haupt.includes(l.properties.name);
const linie=(d,f,b,x="")=>d?`<path d="${d}" fill="none" stroke="${f}" stroke-width="${b}" stroke-linecap="round" stroke-linejoin="round"${x}/>`:"";
const flaeche=(d,f,x="")=>d?`<path d="${d}" fill="${f}"${x}/>`:"";
let P,innen;
if(globus){
  const [lo,la]=A.globus.split(",").map(Number);
  P=geo.geoOrthographic().rotate([-lo,-la]).translate([500,400]).scale(300).clipAngle(90).precision(.4);
  const p=geo.geoPath(P).digits(1);
  innen=`<g filter="url(#gross)"><circle cx="500" cy="400" r="300" fill="${F.himmel}"/>${flaeche(p(feature(W,W.objects.land)),F.moos)}${L.filter(gross).map(l=>flaeche(p(l),farbe)).join("")}${linie(p(mesh(W,W.objects.countries,(a,b)=>a!==b)),F.salbei,1.5)}${linie(p(geo.geoGraticule().step([30,30])()),F.weiss,2,' opacity=".3"')}</g>`;
}else{
  const mitte=A.mitte.split(",").map(Number);
  P=geo.geoMercator().center(mitte).translate([500,400]).scale(1000/(km/(6371*Math.cos(mitte[1]*Math.PI/180)))).clipExtent([[-60,-60],[1060,860]]);
  const p=geo.geoPath(P).digits(1);
  const sicht=L.filter(l=>p(l));
  const rang=km<900?12:km<1500?6:km<4000?3:1,nah=f=>f.properties.scalerank<=rang;
  const seen=[...await natur("ne_10m_lakes"),...km<1500?await natur("ne_10m_lakes_europe"):[]].filter(nah);
  const fluesse=(await natur("ne_10m_rivers_lake_centerlines")).filter(nah);
  const alle=l=>l.map(f=>p(f)||"").join("");
  innen=`<rect x="-60" y="-60" width="1120" height="920" fill="${F.himmel}"/>
<g filter="url(#klein)">${sicht.filter(l=>!gross(l)).map(l=>flaeche(p(l),F.creme)).join("")}</g>
${linie(p(mesh(W,W.objects.countries,(a,b)=>a!==b)),F.stein,4)}
<g filter="url(#gross)">${sicht.filter(gross).map(l=>flaeche(p(l),farbe)).join("")}</g>
${linie(alle(fluesse),F.himmel,3.5)}${flaeche(alle(seen),F.himmel)}`;
}
const rand=`stroke="${F.creme}" stroke-width="8" stroke-linejoin="round" paint-order="stroke"`;
const teile=x=>{const [n,lo,la]=x.split(","),q=P([+lo,+la]).map(v=>Math.round(v));console.log(`${n}: x=${q[0]} y=${q[1]}`);return [n.replace(/[<&>]/g,""),...q]};
const namen=A.name.map(x=>{const [n,a,b]=teile(x);return `<text x="${a}" y="${b}" text-anchor="middle" font-size="34" fill="${F.dunkelholz}" ${rand}>${n}</text>`});
const punkte=A.punkt.map(x=>{const [n,a,b]=teile(x);return [`<circle cx="${a}" cy="${b}" r="13" fill="${F.weiss}"/><circle cx="${a}" cy="${b}" r="7" fill="${F.nacht}"/>`,`<text x="${a+22}" y="${b+11}" font-size="32" fill="${F.nacht}" ${rand}>${n}</text>`]});
writeFileSync(ziel,`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 800" data-thema="${A.thema}">
${innen}
${punkte.length?`<g filter="url(#klein)">${punkte.map(p=>p[0]).join("")}</g>${punkte.map(p=>p[1]).join("")}`:""}${namen.join("")}
</svg>
`);
