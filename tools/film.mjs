// Zeichnet einen Film Bild für Bild und schreibt video/<id>.mp4 samt Titelbild video/<id>.webp.
// Aufruf:  node tools/film.mjs <id> --plan plan.json --ton ton.wav [--bild 3.5,12 --nach verzeichnis]
// plan.json: {"d":Länge,"szenen":[{"name","t","d","saetze":[{"t","d","text"}]}]}. Mit --bild entstehen nur einzelne Standbilder zur Kontrolle.
import {createRequire} from "node:module";
import {readFileSync,writeFileSync,mkdirSync,rmSync} from "node:fs";
import {spawn,execFileSync} from "node:child_process";
import {once} from "node:events";
import {dirname,join} from "node:path";
import {fileURLToPath} from "node:url";
import {FILTER} from "./bilder.mjs";
const {chromium}=createRequire(import.meta.url)("playwright"),root=join(dirname(fileURLToPath(import.meta.url)),"..");
const [id,...R]=process.argv.slice(2),A={};for(let i=0;i<R.length;i+=2)A[R[i].slice(2)]=R[i+1];
const plan=JSON.parse(readFileSync(A.plan)),FPS=30,teile=+(A.teile||4);
const schrift=n=>readFileSync(join(root,"fonts",n)).toString("base64");
const seite=`<!DOCTYPE html><style>@font-face{font-family:Inter;src:url(data:font/woff2;base64,${schrift("inter.woff2")});font-weight:100 900}</style><canvas id="f" width="1080" height="1920"></canvas>`;
const b=await chromium.launch();
async function neu(){
  const p=await b.newPage();p.on("pageerror",e=>console.error("FEHLER",e.message));await p.setContent(seite);
  await p.addScriptTag({content:readFileSync(join(root,"tools/film-buehne.js"),"utf8")});await p.addScriptTag({content:readFileSync(join(root,"video/quelle",id+".js"),"utf8")});
  await p.evaluate(async([d,pl])=>{await document.fonts.load("650 40px Inter");await laden(d);PLAN=pl;c=document.getElementById("f").getContext("2d")},[FILTER(schrift),plan]);return p;
}
const hol=async(p,t,g=.93)=>Buffer.from((await p.evaluate(([t,g])=>{bild(t);return document.getElementById("f").toDataURL("image/jpeg",g)},[t,g])).split(",")[1],"base64");
if(A.bild){
  const p=await neu();mkdirSync(A.nach,{recursive:true});
  for(const t of A.bild.split(",").map(Number))writeFileSync(join(A.nach,t.toFixed(2).padStart(6,"0")+".jpg"),await hol(p,t,.85));
}else{
  const N=Math.round(plan.d*FPS),tmp=join("/tmp","film-"+id);rmSync(tmp,{recursive:true,force:true});mkdirSync(tmp,{recursive:true});
  await Promise.all(Array.from({length:teile},async(_,k)=>{
    const p=await neu(),von=Math.floor(N*k/teile),bis=Math.floor(N*(k+1)/teile);
    const f=spawn("ffmpeg",["-v","error","-y","-f","image2pipe","-c:v","mjpeg","-r",""+FPS,"-i","-","-c:v","libx264","-preset","veryfast","-crf","16","-threads","1","-pix_fmt","yuv420p",join(tmp,k+".mp4")],{stdio:["pipe","inherit","inherit"]});
    for(let i=von;i<bis;i++)if(!f.stdin.write(await hol(p,i/FPS)))await once(f.stdin,"drain");
    f.stdin.end();await once(f,"close");
  }));
  writeFileSync(join(tmp,"l.txt"),Array.from({length:teile},(_,k)=>`file '${k}.mp4'`).join("\n"));
  const z=join(root,"video",id+".mp4");
  // 720 mal 1280 reicht auf dem Handy und hält die Datei klein
  execFileSync("ffmpeg",["-v","error","-y","-f","concat","-i",join(tmp,"l.txt"),"-i",A.ton,"-vf","scale=720:1280:flags=lanczos","-c:v","libx264","-preset","medium","-crf","24","-pix_fmt","yuv420p","-c:a","aac","-b:a","112k","-movflags","+faststart","-shortest",z],{stdio:"inherit"});
}
await b.close();
