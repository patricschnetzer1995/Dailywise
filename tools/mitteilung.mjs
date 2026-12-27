/* Mitteilung zum Artikel des Tages, läuft in GitHub Actions (.github/workflows/mitteilung.yml).
   Die App legt beim Einschalten und bei einer neuen Uhrzeit ein Issue «Mitteilung» an. Darin stehen Push-Adresse und Uhrzeiten, verschlüsselt,
   weil das Repo öffentlich ist. Öffnen kann es nur das Secret WARUM. Es entsteht auf dem Handy und besteht aus zwei privaten Schlüsseln:
   VAPID.Entschlüsselung. Im Issue vermerkt der Lauf unverschlüsselt, an welchem Tag zuletzt gesendet wurde.
   Nie Push-Adresse oder Schlüssel ausgeben, die Protokolle sind öffentlich. */
import crypto from "node:crypto";import fs from "node:fs";import {pathToFileURL} from "node:url";
const b64=b=>Buffer.from(b).toString("base64url"),un=s=>Buffer.from(s,"base64url");
const kurve=d=>{const e=crypto.createECDH("prime256v1");e.setPrivateKey(un(d));return e};
const hkdf=(ikm,salt,info,n)=>Buffer.from(crypto.hkdfSync("sha256",ikm,salt,info,n));

/** Öffnet den Text aus der App: öffentlicher Einmalschlüssel (65), Nonce (12), AES-GCM. */
export function oeffnen(text,d){
 const b=un(text),pub=b.subarray(0,65),k=hkdf(kurve(d).computeSecret(pub),pub,"warum",32),c=crypto.createDecipheriv("aes-256-gcm",k,b.subarray(65,77));
 c.setAuthTag(b.subarray(-16));return JSON.parse(Buffer.concat([c.update(b.subarray(77,-16)),c.final()]).toString());
}
/** Verschlüsselt die Nachricht für das Handy (RFC 8291, aes128gcm). */
export function packen(sub,text){
 const ua=un(sub.keys.p256dh),e=crypto.createECDH("prime256v1");e.generateKeys();const as=e.getPublicKey(),salt=crypto.randomBytes(16);
 const ikm=hkdf(e.computeSecret(ua),un(sub.keys.auth),Buffer.concat([Buffer.from("WebPush: info\0"),ua,as]),32);
 const c=crypto.createCipheriv("aes-128-gcm",hkdf(ikm,salt,"Content-Encoding: aes128gcm\0",16),hkdf(ikm,salt,"Content-Encoding: nonce\0",12));
 const kopf=Buffer.alloc(21);salt.copy(kopf);kopf.writeUInt32BE(4096,16);kopf[20]=65;
 return Buffer.concat([kopf,as,c.update(Buffer.concat([Buffer.from(text),Buffer.from([2])])),c.final(),c.getAuthTag()]);
}
/** Ausweis des Absenders (RFC 8292). */
export function ausweis(endpoint,d,seite){
 const pub=kurve(d).getPublicKey(),j=x=>b64(JSON.stringify(x)),t=j({typ:"JWT",alg:"ES256"})+"."+j({aud:new URL(endpoint).origin,exp:Math.floor(Date.now()/1e3)+43200,sub:seite});
 const key=crypto.createPrivateKey({format:"jwk",key:{kty:"EC",crv:"P-256",d:b64(un(d)),x:b64(pub.subarray(1,33)),y:b64(pub.subarray(33))}});
 return `vapid t=${t}.${b64(crypto.sign("sha256",Buffer.from(t),{key,dsaEncoding:"ieee-p1363"}))}, k=${b64(pub)}`;
}
/** Datum und Minute in der Schweiz. */
export function jetzt(d=new Date()){
 const p=Object.fromEntries(new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Zurich",hourCycle:"h23",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit"}).formatToParts(d).map(x=>[x.type,x.value]));
 return {tag:`${p.year}-${p.month}-${p.day}`,min:+p.hour*60+ +p.minute+p.second/60};
}
export const ziel=(x,tag)=>{const w=[0,6].includes(new Date(tag+"T12:00Z").getUTCDay())?x.we:x.wt,[h,m]=w.split(":").map(Number);return h*60+m};
/** Safari zeigt diese Form selbst an und öffnet beim Antippen «navigate». Andere Browser: sw.js. */
export const nachricht=(a,seite)=>JSON.stringify({web_push:8030,notification:{title:a.title,lang:"de-CH",navigate:seite+"#"+a.id}});

async function main(){
 const {GITHUB_REPOSITORY:R,GITHUB_TOKEN:T,WARUM="",SEITE,GITHUB_EVENT_NAME:E}=process.env,[vapid,geheim]=WARUM.trim().split(".");
 const api=async(p,o={})=>{const r=await fetch(`https://api.github.com/repos/${R}/${p}`,{...o,headers:{Authorization:"Bearer "+T,Accept:"application/vnd.github+json"}});if(!r.ok)throw new Error(`GitHub ${r.status}`);return r.json()};
 const aendern=(n,x)=>api("issues/"+n,{method:"PATCH",body:JSON.stringify(x)});
 const neustes=async()=>{for(let s=1;s<20;s++){const L=await api(`issues?state=all&creator=${R.split("/")[0]}&per_page=100&page=${s}`),i=L.find(x=>x.title==="Mitteilung"&&!x.pull_request&&x.state_reason!=="not_planned");if(i||L.length<100)return i}};
 const lesen=i=>{const[t,...rest]=i.body.trim().split(/\s+/);return {t,x:oeffnen(t,geheim),zuletzt:rest.at(-1)||""}};
 const artikel=async tag=>{const r=await fetch(`https://raw.githubusercontent.com/${R}/main/articles.json?${Date.now()}`);if(!r.ok)throw new Error("Artikel nicht geladen");const A=(await r.json()).filter(a=>!a.wunsch&&a.date<=tag).sort((a,b)=>a.date<b.date?1:-1);return A[0]};
 const senden=async(x,a)=>{const r=await fetch(x.sub.endpoint,{method:"POST",headers:{Authorization:ausweis(x.sub.endpoint,vapid,SEITE),"Content-Encoding":"aes128gcm","Content-Type":"application/octet-stream",TTL:"43200",Urgency:"high"},body:packen(x.sub,nachricht(a,SEITE))});console.log("Push-Dienst:",r.status);return r.status};

 if(E==="issues"){ // eben eingeschaltet oder neue Uhrzeit
  const i=JSON.parse(fs.readFileSync(process.env.GITHUB_EVENT_PATH)).issue;let ok=false;
  try{
   const {t,x}=lesen(i),{tag,min}=jetzt(),vorbei=min>=ziel(x,tag);
   let a=await artikel(tag);if(a.date===tag&&!vorbei){const g=new Date(tag+"T12:00Z");g.setUTCDate(g.getUTCDate()-1);a=await artikel(g.toISOString().slice(0,10))}
   ok=!x.test||await senden(x,a)<300;
   if(ok&&vorbei)await aendern(i.number,{body:t+"\n\n"+tag});
  }catch(e){console.log("Nicht möglich:",e.code||e.name)}
  await aendern(i.number,{state:"closed",state_reason:ok?"completed":"not_planned"});return;
 }
 if(!geheim)return console.log("Noch nicht eingerichtet");
 const start=jetzt();
 for(;;){
  const i=await neustes();if(!i)return console.log("Keine Mitteilung bestellt");
  let y;try{y=lesen(i)}catch{return console.log("Das Secret passt nicht zur Bestellung")}
  const {t,x,zuletzt}=y,{tag,min}=jetzt(),w=ziel(x,tag)-min;
  if(tag!==start.tag||zuletzt===tag||zuletzt==="aus"||w>75||w<-180)return console.log("Jetzt nichts zu senden");
  if(w>0){console.log("Warte",Math.ceil(w),"Minuten");await new Promise(ok=>setTimeout(ok,w*6e4+500));continue}
  const a=await artikel(tag);if(!a||a.date!==tag)return console.log("Heute noch kein Artikel");
  // Zuerst vermerken: Läuft gleichzeitig ein zweiter Lauf, kommt die Mitteilung trotzdem nur einmal.
  await new Promise(ok=>setTimeout(ok,(Number(process.env.GITHUB_RUN_ID)%8)*1500));
  if(lesen(await neustes()).zuletzt===tag)return console.log("Schon gesendet");
  await aendern(i.number,{body:t+"\n\n"+tag});const s=await senden(x,a);
  if(s===404||s===410)await aendern(i.number,{body:t+"\n\naus"});
  else if(s>=300){await aendern(i.number,{body:t+(zuletzt?"\n\n"+zuletzt:"")});process.exitCode=1}
  return;
 }
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)await main();
