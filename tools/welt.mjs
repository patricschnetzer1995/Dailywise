// Erzeugt art/welt.svg für die Weltkarte unter Entdecken. Daten: Natural Earth, gemeinfrei. Nur nötig, wenn sich die Karte ändern soll.
// Vorbereitung:  npm i --prefix /tmp/karte world-atlas@2 d3-geo@3 topojson-client@3 topojson-simplify@3
// Mercator, 1000 breit, 0/0 liegt bei 180° West und 85,05° Nord. index.html rechnet Orte mit der gleichen Formel um.
import {readFileSync,writeFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {join} from "node:path";
const M=join(process.env.KARTE||"/tmp/karte","node_modules");
const paket=n=>import(pathToFileURL(join(M,n,JSON.parse(readFileSync(join(M,n,"package.json"),"utf8")).module||"src/index.js")));
const geo=await paket("d3-geo"),{feature,mesh}=await paket("topojson-client"),{presimplify,simplify}=await paket("topojson-simplify");
const W=simplify(presimplify(JSON.parse(readFileSync(join(M,"world-atlas/countries-50m.json"),"utf8"))),.09);
W.objects.countries.geometries=W.objects.countries.geometries.filter(g=>g.properties.name!=="Antarctica");
const p=geo.geoPath(geo.geoMercator().scale(1000/(2*Math.PI)).translate([500,500])).digits(1);
// Winzige Inseln, die beim Vereinfachen verkehrt herum geraten, würden die ganze Karte füllen.
const land=feature(W,W.objects.countries).features.map(f=>{
  const c=(f.geometry.type==="Polygon"?[f.geometry.coordinates]:f.geometry.coordinates).filter(k=>geo.geoArea({type:"Polygon",coordinates:k})<2*Math.PI);
  return p({type:"MultiPolygon",coordinates:c})||"";
}).join("");
writeFileSync("art/welt.svg",`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000"><path class="land" d="${land}"/><path class="grenze" d="${p(mesh(W,W.objects.countries,(a,b)=>a!==b))}"/></svg>\n`);
